"""PostgreSQL read-only DatabaseAdapter backed by psycopg3 ConnectionPool."""
from __future__ import annotations

import json
import time
import uuid
from datetime import date, datetime, time as dt_time
from decimal import Decimal
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool, PoolTimeout

from ..config import Settings
from ..errors import ErrorCode, QueryBridgeError
from .interface import (
    ColumnInfo,
    ConstraintInfo,
    DatabaseAdapter,
    IndexInfo,
    ObjectSummary,
    QueryResult,
    SchemaInfo,
    TableStatistics,
)


def _to_json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Decimal):
        return float(value) if value.is_finite() else str(value)
    if isinstance(value, (datetime, date, dt_time)):
        return value.isoformat()
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, bytes):
        return f"<bytes:{len(value)}>"
    if isinstance(value, (list, tuple)):
        return [_to_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    return str(value)


def _map_pg_error(exc: Exception) -> QueryBridgeError:
    if isinstance(exc, QueryBridgeError):
        return exc
    if isinstance(exc, PoolTimeout):
        return QueryBridgeError(
            ErrorCode.DATABASE_CONNECTION_ERROR,
            "Database connection pool is temporarily exhausted. Please retry shortly.",
            retryable=True,
        )
    if isinstance(exc, psycopg.errors.QueryCanceled):
        return QueryBridgeError(
            ErrorCode.QUERY_TIMEOUT,
            "Query exceeded the configured execution timeout and was cancelled.",
            retryable=False,
        )
    if isinstance(exc, psycopg.errors.ReadOnlySqlTransaction):
        return QueryBridgeError(
            ErrorCode.QUERY_VALIDATION_FAILED,
            "Write operations are forbidden by the read-only PostgreSQL session.",
            retryable=False,
        )
    if isinstance(exc, psycopg.errors.InsufficientPrivilege):
        return QueryBridgeError(
            ErrorCode.QUERY_VALIDATION_FAILED,
            "Access denied by PostgreSQL role permissions.",
            retryable=False,
        )
    if isinstance(exc, psycopg.errors.UndefinedTable):
        return QueryBridgeError(
            ErrorCode.OBJECT_NOT_FOUND,
            "Requested schema or table/view does not exist.",
            retryable=False,
        )
    if isinstance(exc, psycopg.errors.UndefinedColumn):
        return QueryBridgeError(
            ErrorCode.DATABASE_EXECUTION_ERROR,
            "Referenced column does not exist on the target table/view.",
            retryable=False,
        )
    if isinstance(exc, psycopg.OperationalError):
        return QueryBridgeError(
            ErrorCode.DATABASE_CONNECTION_ERROR,
            "Unable to connect to PostgreSQL.",
            retryable=True,
        )
    return QueryBridgeError(
        ErrorCode.DATABASE_EXECUTION_ERROR,
        "Database query execution failed.",
        retryable=False,
    )


class PostgresAdapter(DatabaseAdapter):
    """Read-only PostgreSQL adapter using pg_catalog for non-owner constraint discovery."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        conninfo = psycopg.conninfo.make_conninfo(
            host=settings.db_host,
            port=settings.db_port,
            dbname=settings.db_name,
            user=settings.db_user,
            password=settings.db_password.get_secret_value(),
            connect_timeout=settings.connect_timeout_seconds,
            application_name="querybridge-mcp",
        )
        self._pool = ConnectionPool(
            conninfo=conninfo,
            min_size=settings.db_pool_min,
            max_size=settings.db_pool_max,
            timeout=settings.connect_timeout_seconds,
            open=True,
            kwargs={"autocommit": False, "row_factory": dict_row},
        )

    def _prepare_readonly_tx(self, cur: psycopg.Cursor[Any], timeout_seconds: int) -> None:
        timeout_ms = max(1000, int(timeout_seconds * 1000))
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute(f"SELECT set_config('statement_timeout', %s, true)", (f"{timeout_ms}ms",))

    def check_health(self) -> dict[str, Any]:
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, self._settings.connect_timeout_seconds)
                    cur.execute(
                        """
                        SELECT
                            current_database() AS database_name,
                            current_user AS db_role,
                            current_setting('default_transaction_read_only') AS default_transaction_read_only,
                            current_setting('statement_timeout') AS statement_timeout
                        """
                    )
                    row = cur.fetchone()
                conn.rollback()
            return dict(row or {})
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def list_schemas(self, allowed_schemas: tuple[str, ...]) -> list[SchemaInfo]:
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, self._settings.query_timeout_seconds)
                    cur.execute(
                        """
                        SELECT n.nspname AS schema_name, obj_description(n.oid, 'pg_namespace') AS description
                        FROM pg_catalog.pg_namespace n
                        WHERE n.nspname = ANY(%s)
                        ORDER BY n.nspname
                        """,
                        (list(allowed_schemas),),
                    )
                    rows = cur.fetchall()
                conn.rollback()
            return [SchemaInfo(schema_name=r["schema_name"], description=r["description"]) for r in rows]
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def list_objects(self, schema: str, *, pattern: str | None = None) -> list[ObjectSummary]:
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, self._settings.query_timeout_seconds)
                    if pattern:
                        cur.execute(
                            """
                            SELECT n.nspname AS schema_name,
                                   c.relname AS object_name,
                                   CASE c.relkind
                                       WHEN 'r' THEN 'table'
                                       WHEN 'v' THEN 'view'
                                       WHEN 'm' THEN 'materialized_view'
                                       WHEN 'p' THEN 'partitioned_table'
                                       ELSE c.relkind::text
                                   END AS object_type,
                                   GREATEST(c.reltuples::bigint, 0) AS estimated_rows,
                                   pg_total_relation_size(c.oid) AS total_size_bytes,
                                   obj_description(c.oid, 'pg_class') AS description
                            FROM pg_catalog.pg_class c
                            JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                            WHERE n.nspname = %s
                              AND c.relkind IN ('r', 'v', 'm', 'p')
                              AND c.relname ILIKE %s
                            ORDER BY c.relname
                            """,
                            (schema, pattern),
                        )
                    else:
                        cur.execute(
                            """
                            SELECT n.nspname AS schema_name,
                                   c.relname AS object_name,
                                   CASE c.relkind
                                       WHEN 'r' THEN 'table'
                                       WHEN 'v' THEN 'view'
                                       WHEN 'm' THEN 'materialized_view'
                                       WHEN 'p' THEN 'partitioned_table'
                                       ELSE c.relkind::text
                                   END AS object_type,
                                   GREATEST(c.reltuples::bigint, 0) AS estimated_rows,
                                   pg_total_relation_size(c.oid) AS total_size_bytes,
                                   obj_description(c.oid, 'pg_class') AS description
                            FROM pg_catalog.pg_class c
                            JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                            WHERE n.nspname = %s
                              AND c.relkind IN ('r', 'v', 'm', 'p')
                            ORDER BY c.relname
                            """,
                            (schema,),
                        )
                    rows = cur.fetchall()
                conn.rollback()
            return [ObjectSummary(**r) for r in rows]
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def describe_object(self, schema: str, object_name: str) -> tuple[ObjectSummary, list[ColumnInfo]]:
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, self._settings.query_timeout_seconds)
                    cur.execute(
                        """
                        SELECT c.oid,
                               n.nspname AS schema_name,
                               c.relname AS object_name,
                               CASE c.relkind
                                   WHEN 'r' THEN 'table'
                                   WHEN 'v' THEN 'view'
                                   WHEN 'm' THEN 'materialized_view'
                                   WHEN 'p' THEN 'partitioned_table'
                                   ELSE c.relkind::text
                               END AS object_type,
                               GREATEST(c.reltuples::bigint, 0) AS estimated_rows,
                               pg_total_relation_size(c.oid) AS total_size_bytes,
                               obj_description(c.oid, 'pg_class') AS description
                        FROM pg_catalog.pg_class c
                        JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = %s AND c.relname = %s
                          AND c.relkind IN ('r', 'v', 'm', 'p')
                        """,
                        (schema, object_name),
                    )
                    obj = cur.fetchone()
                    if not obj:
                        raise QueryBridgeError(
                            ErrorCode.OBJECT_NOT_FOUND,
                            f"Object '{schema}.{object_name}' was not found.",
                            retryable=False,
                        )
                    cur.execute(
                        """
                        SELECT a.attname AS column_name,
                               pg_catalog.format_type(a.atttypid, a.atttypmod) AS data_type,
                               a.attnum AS ordinal_position,
                               NOT a.attnotnull AS is_nullable,
                               pg_catalog.pg_get_expr(d.adbin, d.adrelid) AS column_default,
                               col_description(a.attrelid, a.attnum) AS description
                        FROM pg_catalog.pg_attribute a
                        LEFT JOIN pg_catalog.pg_attrdef d
                          ON d.adrelid = a.attrelid AND d.adnum = a.attnum
                        WHERE a.attrelid = %s
                          AND a.attnum > 0
                          AND NOT a.attisdropped
                        ORDER BY a.attnum
                        """,
                        (obj["oid"],),
                    )
                    col_rows = cur.fetchall()
                conn.rollback()
            obj.pop("oid", None)
            return ObjectSummary(**obj), [ColumnInfo(**c) for c in col_rows]
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def get_constraints(self, schema: str, object_name: str) -> list[ConstraintInfo]:
        """Uses pg_catalog.pg_constraint so non-owner read-only roles can inspect constraints."""
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, self._settings.query_timeout_seconds)
                    cur.execute(
                        """
                        SELECT con.conname AS constraint_name,
                               CASE con.contype
                                   WHEN 'p' THEN 'PRIMARY KEY'
                                   WHEN 'f' THEN 'FOREIGN KEY'
                                   WHEN 'u' THEN 'UNIQUE'
                               END AS constraint_type,
                               ARRAY(
                                   SELECT a.attname
                                   FROM unnest(con.conkey) WITH ORDINALITY AS k(attnum, ord)
                                   JOIN pg_catalog.pg_attribute a
                                     ON a.attrelid = con.conrelid AND a.attnum = k.attnum
                                   ORDER BY k.ord
                               ) AS columns,
                               rn.nspname AS ref_schema,
                               rc.relname AS ref_table,
                               CASE WHEN con.confrelid <> 0 THEN ARRAY(
                                   SELECT a.attname
                                   FROM unnest(con.confkey) WITH ORDINALITY AS k(attnum, ord)
                                   JOIN pg_catalog.pg_attribute a
                                     ON a.attrelid = con.confrelid AND a.attnum = k.attnum
                                   ORDER BY k.ord
                               ) ELSE ARRAY[]::text[] END AS ref_columns
                        FROM pg_catalog.pg_constraint con
                        JOIN pg_catalog.pg_class c ON c.oid = con.conrelid
                        JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                        LEFT JOIN pg_catalog.pg_class rc ON rc.oid = NULLIF(con.confrelid, 0)
                        LEFT JOIN pg_catalog.pg_namespace rn ON rn.oid = rc.relnamespace
                        WHERE n.nspname = %s
                          AND c.relname = %s
                          AND con.contype IN ('p', 'f', 'u')
                        ORDER BY con.contype, con.conname
                        """,
                        (schema, object_name),
                    )
                    rows = cur.fetchall()
                conn.rollback()
            return [
                ConstraintInfo(
                    constraint_name=r["constraint_name"],
                    constraint_type=r["constraint_type"],
                    columns=list(r["columns"] or []),
                    ref_schema=r["ref_schema"],
                    ref_table=r["ref_table"],
                    ref_columns=list(r["ref_columns"] or []),
                )
                for r in rows
            ]
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def get_table_statistics(self, schema: str, object_name: str) -> TableStatistics:
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, self._settings.query_timeout_seconds)
                    cur.execute(
                        """
                        SELECT c.oid,
                               n.nspname AS schema_name,
                               c.relname AS object_name,
                               GREATEST(c.reltuples::bigint, 0) AS estimated_rows,
                               pg_total_relation_size(c.oid) AS total_size_bytes,
                               pg_relation_size(c.oid) AS table_size_bytes,
                               pg_indexes_size(c.oid) AS index_size_bytes
                        FROM pg_catalog.pg_class c
                        JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = %s AND c.relname = %s
                          AND c.relkind IN ('r', 'v', 'm', 'p')
                        """,
                        (schema, object_name),
                    )
                    row = cur.fetchone()
                    if not row:
                        raise QueryBridgeError(
                            ErrorCode.OBJECT_NOT_FOUND,
                            f"Object '{schema}.{object_name}' was not found.",
                            retryable=False,
                        )
                    cur.execute(
                        """
                        SELECT indexname AS index_name, indexdef AS definition
                        FROM pg_catalog.pg_indexes
                        WHERE schemaname = %s AND tablename = %s
                        ORDER BY indexname
                        """,
                        (schema, object_name),
                    )
                    idxs = [IndexInfo(**r) for r in cur.fetchall()]
                conn.rollback()
            row.pop("oid", None)
            return TableStatistics(**row, indexes=idxs)
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def execute_readonly(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None,
        *,
        max_rows: int,
        max_result_bytes: int,
        timeout_seconds: int,
    ) -> QueryResult:
        t0 = time.monotonic()
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, timeout_seconds)
                    if params is None:
                        cur.execute(sql)
                    else:
                        cur.execute(sql, params)
                    col_names = [d.name for d in (cur.description or [])]
                    fetched = cur.fetchmany(max_rows + 1)
                conn.rollback()

            truncated = len(fetched) > max_rows
            truncation_reason: str | None = "max_rows" if truncated else None
            trimmed = fetched[:max_rows]

            rows: list[list[Any]] = []
            byte_budget = 2  # JSON array brackets
            for r in trimmed:
                row_vals = [_to_json_safe(r[c]) for c in col_names]
                encoded_len = len(json.dumps(row_vals, ensure_ascii=False)) + 1
                if byte_budget + encoded_len > max_result_bytes:
                    truncated = True
                    truncation_reason = "max_result_bytes"
                    break
                rows.append(row_vals)
                byte_budget += encoded_len

            elapsed_ms = (time.monotonic() - t0) * 1000.0
            return QueryResult(
                columns=col_names,
                rows=rows,
                row_count=len(rows),
                truncated=truncated,
                truncation_reason=truncation_reason,
                elapsed_ms=elapsed_ms,
            )
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def explain_readonly(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None,
        *,
        timeout_seconds: int,
    ) -> dict[str, Any]:
        """Run EXPLAIN (FORMAT JSON) without ANALYZE (does not execute query)."""
        explain_sql = f"EXPLAIN (FORMAT JSON) {sql}"
        try:
            with self._pool.connection() as conn:
                with conn.cursor() as cur:
                    self._prepare_readonly_tx(cur, timeout_seconds)
                    if params is None:
                        cur.execute(explain_sql)
                    else:
                        cur.execute(explain_sql, params)
                    row = cur.fetchone()
                conn.rollback()
            plan = row.get("QUERY PLAN") if isinstance(row, dict) else row
            return {"plan": plan}
        except Exception as exc:
            raise _map_pg_error(exc) from exc

    def close(self) -> None:
        self._pool.close()

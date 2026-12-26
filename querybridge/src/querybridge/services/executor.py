"""Read-only query execution & dynamic SQL services (§5.6, §5.8, §7.2)."""
from __future__ import annotations

from typing import Any

from ..config import Settings
from ..db.interface import DatabaseAdapter
from ..errors import ErrorCode, QueryBridgeError
from ..logging_audit import AuditLogger
from .formatter import format_success, new_query_id
from .sql_policy import SqlPolicyValidator


class QueryExecutionService:
    """Revalidates every SQL statement immediately before execution and emits audit logs."""

    def __init__(
        self,
        adapter: DatabaseAdapter,
        validator: SqlPolicyValidator,
        settings: Settings,
        audit: AuditLogger,
    ) -> None:
        self._adapter = adapter
        self._validator = validator
        self._settings = settings
        self._audit = audit

    def validate_only(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None = None,
        *,
        tool_name: str = "validate_sql_query",
    ) -> dict[str, Any]:
        qid = new_query_id()
        try:
            outcome = self._validator.validate(sql, params)
            self._audit.emit(
                "sql_validation",
                query_id=qid,
                tool=tool_name,
                outcome="allowed",
                sql=sql,
                extra={"referenced_objects": outcome.referenced_objects},
            )
            return {
                "allowed": True,
                "referenced_objects": outcome.referenced_objects,
                "warnings": outcome.warnings,
            }
        except QueryBridgeError as exc:
            self._audit.emit(
                "sql_validation",
                query_id=qid,
                tool=tool_name,
                outcome="rejected",
                error_code=exc.code.value,
                sql=sql,
            )
            raise

    def execute_readonly(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None = None,
        *,
        max_rows: int | None = None,
        tool_name: str = "execute_readonly_query",
    ) -> dict[str, Any]:
        qid = new_query_id()
        effective_max_rows = self._settings.max_rows
        if max_rows is not None:
            if max_rows < 1:
                raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "max_rows must be >= 1.")
            effective_max_rows = min(max_rows, self._settings.max_rows)

        try:
            outcome = self._validator.validate(sql, params)
            result = self._adapter.execute_readonly(
                sql,
                params,
                max_rows=effective_max_rows,
                max_result_bytes=self._settings.max_result_bytes,
                timeout_seconds=self._settings.query_timeout_seconds,
            )
            warnings = list(outcome.warnings)
            if result.truncated:
                warnings.append(
                    f"Result was truncated due to {result.truncation_reason} "
                    f"(returned {result.row_count} rows; do not treat as complete)."
                )
            self._audit.emit(
                "sql_execution",
                query_id=qid,
                tool=tool_name,
                outcome="success",
                duration_ms=result.elapsed_ms,
                row_count=result.row_count,
                truncated=result.truncated,
                sql=sql,
                extra={"referenced_objects": outcome.referenced_objects},
            )
            return format_success(
                columns=result.columns,
                rows=result.rows,
                query_id=qid,
                elapsed_ms=result.elapsed_ms,
                truncated=result.truncated,
                truncation_reason=result.truncation_reason,
                source_objects=outcome.referenced_objects,
                warnings=warnings,
                extra_metadata={"effective_max_rows": effective_max_rows},
            )
        except QueryBridgeError as exc:
            self._audit.emit(
                "sql_execution",
                query_id=qid,
                tool=tool_name,
                outcome="rejected" if exc.code in (ErrorCode.QUERY_VALIDATION_FAILED, ErrorCode.QUERY_PARSE_ERROR) else "error",
                error_code=exc.code.value,
                sql=sql,
            )
            raise

    def explain_query(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None = None,
    ) -> dict[str, Any]:
        qid = new_query_id()
        try:
            outcome = self._validator.validate(sql, params)
            plan = self._adapter.explain_readonly(
                sql,
                params,
                timeout_seconds=self._settings.query_timeout_seconds,
            )
            self._audit.emit(
                "sql_explain",
                query_id=qid,
                tool="explain_query",
                outcome="success",
                sql=sql,
                extra={"referenced_objects": outcome.referenced_objects},
            )
            return {
                "query_id": qid,
                "mode": "EXPLAIN (FORMAT JSON) — ANALYZE disabled",
                "referenced_objects": outcome.referenced_objects,
                "plan": plan["plan"],
                "warnings": outcome.warnings,
            }
        except QueryBridgeError as exc:
            self._audit.emit(
                "sql_explain",
                query_id=qid,
                tool="explain_query",
                outcome="error",
                error_code=exc.code.value,
                sql=sql,
            )
            raise

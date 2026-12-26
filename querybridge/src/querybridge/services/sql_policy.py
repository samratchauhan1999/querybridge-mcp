"""Centralized PostgreSQL-aware SQL policy and AST validator (§5.7, §7.4).

Uses SQLGlot (postgres dialect) to fail closed on any parse error, multi-statement,
write/DDL/admin construct, non-allowlisted schema, or unsafe function.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import sqlglot
from sqlglot import exp

from ..errors import ErrorCode, QueryBridgeError

# Forbidden AST statement / clause node types anywhere in the query tree
_FORBIDDEN_NODE_TYPES = tuple(
    t for t in (
        getattr(exp, name, None)
        for name in (
            "Insert", "Update", "Delete", "Merge", "Create", "Alter", "Drop",
            "TruncateTable", "Command", "Copy", "Grant", "Revoke",
            "Commit", "Rollback", "Transaction", "Set", "Pragma", "Use",
            "Lock", "Into", "LoadData", "Describe", "Cache", "Refresh",
            "Analyze", "Vacuum", "Call", "Execute",
        )
    )
    if t is not None
)

_ALLOWED_ROOT_TYPES = tuple(
    t for t in (
        getattr(exp, name, None)
        for name in ("Select", "Union", "Intersect", "Except", "Subquery")
    )
    if t is not None
)

# Dangerous PostgreSQL functions / prefixes
_FORBIDDEN_FUNCTIONS = {
    "pg_sleep",
    "pg_sleep_for",
    "pg_sleep_until",
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "pg_ls_logdir",
    "pg_ls_waldir",
    "pg_stat_file",
    "pg_execute_server_program",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_rotate_logfile",
    "pg_export_snapshot",
    "set_config",
    "current_setting",
    "nextval",
    "setval",
    "currval",
    "lastval",
    "query_to_xml",
    "table_to_xml",
    "schema_to_xml",
    "database_to_xml",
    "copy_from",
    "copy_to",
}

_FORBIDDEN_FUNC_PREFIXES = ("dblink", "lo_", "pg_advisory_", "pg_logical_", "pg_replication_", "txid_")

# Matches single-quoted strings, dollar-quoted strings, SQL comments, OR psycopg named/positional params
_TOKEN_RE = re.compile(
    r"'(?:''|[^'])*'"           # single-quoted string
    r"|\$\$[\s\S]*?\$\$"        # dollar-quoted string
    r"|--[^\n]*"                # line comment
    r"|/\*[\s\S]*?\*/"          # block comment
    r"|%\(([A-Za-z_][A-Za-z0-9_]*)\)s"  # named psycopg param %(name)s
    r"|(?<!%)%s"                # positional psycopg param %s
)

_CROSS_DATASET_DOMAINS = {
    "olist": "olist",
    "ibm_hr": "hr",
    "paysim": "paysim",
    "support_tickets": "support",
    "nyc_taxi": "nyc_taxi",
}


def _dataset_group(schema: str, table: str) -> str | None:
    if schema.lower() != "raw":
        return None
    tl = table.lower()
    for prefix, grp in _CROSS_DATASET_DOMAINS.items():
        if tl.startswith(prefix):
            return grp
    return None


@dataclass(frozen=True)
class ValidationOutcome:
    allowed: bool
    referenced_objects: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    reason_code: str | None = None
    reason: str | None = None


def _mask_params_and_check(
    sql: str,
    params: dict[str, Any] | list[Any] | tuple[Any, ...] | None,
) -> tuple[str, list[str]]:
    """Replace psycopg parameter placeholders with AST-safe identifiers for parsing ONLY.

    Also verifies provided parameters match placeholders without mutating the SQL
    sent to PostgreSQL.
    """
    named_found: list[str] = []
    positional_count = 0
    warnings: list[str] = []

    def _repl(match: re.Match[str]) -> str:
        nonlocal positional_count
        if match.group(1) is not None:
            name = match.group(1)
            named_found.append(name)
            return f"__qb_param_{len(named_found)}__"
        text = match.group(0)
        if text == "%s":
            positional_count += 1
            return f"__qb_pos_{positional_count}__"
        return text

    masked = _TOKEN_RE.sub(_repl, sql)

    if named_found and positional_count:
        raise QueryBridgeError(
            ErrorCode.INVALID_TOOL_INPUT,
            "Do not mix named (%(name)s) and positional (%s) parameter styles in the same query.",
        )

    if named_found:
        if not isinstance(params, dict):
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                "Query contains named placeholders (%(name)s) so 'params' must be a JSON object.",
            )
        missing = sorted(set(named_found) - set(params.keys()))
        if missing:
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                f"Missing required bound parameter(s): {missing}",
            )
    elif positional_count:
        if not isinstance(params, (list, tuple)):
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                "Query contains positional placeholders (%s) so 'params' must be a list.",
            )
        if len(params) != positional_count:
            raise QueryBridgeError(
                ErrorCode.INVALID_TOOL_INPUT,
                f"Parameter count mismatch: expected {positional_count}, got {len(params)}.",
            )
    elif params:
        warnings.append("Parameters were provided, but no placeholders were detected in the SQL.")

    return masked, warnings


class SqlPolicyValidator:
    """Enforces read-only, single-statement, allowlisted PostgreSQL SQL policy."""

    def __init__(self, allowed_schemas: tuple[str, ...], max_sql_length: int = 20000) -> None:
        self._allowed_schemas = {s.lower() for s in allowed_schemas}
        self._max_sql_length = max_sql_length

    def validate(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None = None,
        *,
        allow_cross_dataset_warning: bool = True,
    ) -> ValidationOutcome:
        if not isinstance(sql, str) or not sql.strip():
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "SQL query must be a non-empty string.")
        if len(sql) > self._max_sql_length:
            raise QueryBridgeError(
                ErrorCode.QUERY_VALIDATION_FAILED,
                f"SQL query exceeds maximum allowed length ({self._max_sql_length} characters).",
            )

        # Strip single trailing semicolon safely after whitespace check
        cleaned = sql.strip()
        if cleaned.endswith(";"):
            cleaned = cleaned[:-1].rstrip()

        masked_sql, warnings = _mask_params_and_check(cleaned, params)

        try:
            statements = sqlglot.parse(masked_sql, read="postgres")
        except Exception as exc:
            raise QueryBridgeError(
                ErrorCode.QUERY_PARSE_ERROR,
                "SQL could not be parsed safely as PostgreSQL syntax.",
            ) from exc

        # Filter out any trailing empty None entries
        statements = [st for st in statements if st is not None]
        if len(statements) != 1:
            raise QueryBridgeError(
                ErrorCode.QUERY_VALIDATION_FAILED,
                "Exactly one SQL statement is permitted per request.",
            )

        stmt = statements[0]
        if not isinstance(stmt, _ALLOWED_ROOT_TYPES):
            raise QueryBridgeError(
                ErrorCode.QUERY_VALIDATION_FAILED,
                f"Only read-only SELECT / WITH ... SELECT queries are permitted (got {type(stmt).__name__}).",
            )

        # Walk entire AST for forbidden nodes (DML inside CTEs, locking clauses, etc.)
        for node in stmt.walk():
            if isinstance(node, _FORBIDDEN_NODE_TYPES):
                raise QueryBridgeError(
                    ErrorCode.QUERY_VALIDATION_FAILED,
                    f"Disallowed SQL construct detected: {type(node).__name__}.",
                )
            if isinstance(node, exp.Lock):
                raise QueryBridgeError(
                    ErrorCode.QUERY_VALIDATION_FAILED,
                    "Row-locking clauses (FOR UPDATE / FOR SHARE) are not permitted.",
                )

        # Block FOR UPDATE / FOR SHARE raw locking keywords outside string literals
        if re.search(r"\bFOR\s+(UPDATE|NO\s+KEY\s+UPDATE|SHARE|KEY\s+SHARE)\b", masked_sql, re.IGNORECASE):
            # Verify via stripping string literals first
            no_strings = re.sub(r"'(?:''|[^'])*'", "''", masked_sql)
            if re.search(r"\bFOR\s+(UPDATE|NO\s+KEY\s+UPDATE|SHARE|KEY\s+SHARE)\b", no_strings, re.IGNORECASE):
                raise QueryBridgeError(
                    ErrorCode.QUERY_VALIDATION_FAILED,
                    "Row-locking clauses (FOR UPDATE / FOR SHARE) are not permitted.",
                )

        # Check unsafe functions (both Anonymous and typed sqlglot function nodes)
        for func in stmt.find_all(exp.Func):
            fname = func.sql_name().lower() if hasattr(func, "sql_name") else ""
            if isinstance(func, exp.Anonymous):
                fname = (func.name or "").lower()
            if fname in _FORBIDDEN_FUNCTIONS or any(fname.startswith(p) for p in _FORBIDDEN_FUNC_PREFIXES):
                raise QueryBridgeError(
                    ErrorCode.QUERY_VALIDATION_FAILED,
                    f"Function '{fname}' is not permitted by QueryBridge security policy.",
                )

        # Collect CTE names so they are not treated as physical tables
        cte_names = {
            cte.alias_or_name.lower()
            for cte in stmt.find_all(exp.CTE)
            if cte.alias_or_name
        }

        referenced_objects: list[str] = []
        seen_objs: set[str] = set()
        dataset_groups: set[str] = set()

        for tbl in stmt.find_all(exp.Table):
            tname = (tbl.name or "").strip()
            sname = (tbl.db or "").strip()
            cname = (tbl.catalog or "").strip()
            if cname:
                raise QueryBridgeError(
                    ErrorCode.QUERY_VALIDATION_FAILED,
                    "Cross-database references are not permitted.",
                )
            if not sname and tname.lower() in cte_names:
                continue
            if not sname:
                raise QueryBridgeError(
                    ErrorCode.QUERY_VALIDATION_FAILED,
                    f"Table '{tname}' must be explicitly schema-qualified (e.g., raw.{tname}).",
                )
            if sname.lower() not in self._allowed_schemas:
                raise QueryBridgeError(
                    ErrorCode.QUERY_VALIDATION_FAILED,
                    f"Schema '{sname}' is not permitted by the QueryBridge allowlist.",
                )
            fq = f"{sname.lower()}.{tname.lower()}"
            if fq not in seen_objs:
                seen_objs.add(fq)
                referenced_objects.append(fq)
                grp = _dataset_group(sname, tname)
                if grp:
                    dataset_groups.add(grp)

        if allow_cross_dataset_warning and len(dataset_groups) > 1:
            warnings.append(
                f"Query references multiple independent datasets ({sorted(dataset_groups)}). "
                "Do not assume records refer to the same entities across datasets."
            )

        return ValidationOutcome(
            allowed=True,
            referenced_objects=referenced_objects,
            warnings=warnings,
        )

"""Structured audit logger written strictly to stderr (keeps stdout clean for MCP STDIO)."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

caller_id_var: ContextVar[str | None] = ContextVar("querybridge_caller_id", default=None)

_SECRET_KEY_RE = re.compile(r"(pass|secret|token|key|dsn|connection_string|auth)", re.IGNORECASE)
_SECRET_VAL_RE = re.compile(r"(password\s*=\s*\S+|bearer\s+\S+|xai-[A-Za-z0-9_-]+)", re.IGNORECASE)


def redact_value(key: str, value: Any) -> Any:
    if _SECRET_KEY_RE.search(key):
        return "[REDACTED]"
    if isinstance(value, str):
        return _SECRET_VAL_RE.sub("[REDACTED]", value)
    if isinstance(value, dict):
        return {k: redact_value(str(k), v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(key, v) for v in value]
    return value


def query_fingerprint(sql: str) -> str:
    """Stable privacy-preserving SHA-256 fingerprint of normalized SQL."""
    normalized = " ".join(sql.split()).strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


class AuditLogger:
    """Emits privacy-preserving JSON audit records to stderr only."""

    def __init__(self, level: str = "INFO", stream: Any = None) -> None:
        self._logger = logging.getLogger("querybridge.audit")
        self._logger.setLevel(getattr(logging, level.upper(), logging.INFO))
        self._logger.propagate = False
        if not self._logger.handlers:
            handler = logging.StreamHandler(stream or sys.stderr)
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)

    def emit(
        self,
        event: str,
        *,
        query_id: str | None = None,
        tool: str | None = None,
        outcome: str = "ok",
        duration_ms: float | None = None,
        row_count: int | None = None,
        truncated: bool | None = None,
        error_code: str | None = None,
        sql: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        record: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "outcome": outcome,
        }
        caller = caller_id_var.get()
        if caller is not None:
            record["caller"] = caller
        if query_id is not None:
            record["query_id"] = query_id
        if tool is not None:
            record["tool"] = tool
        if duration_ms is not None:
            record["duration_ms"] = round(duration_ms, 2)
        if row_count is not None:
            record["row_count"] = row_count
        if truncated is not None:
            record["truncated"] = truncated
        if error_code is not None:
            record["error_code"] = error_code
        if sql is not None:
            record["sql_fingerprint"] = query_fingerprint(sql)
        if extra:
            for k, v in extra.items():
                record[k] = redact_value(k, v)
        self._logger.info(json.dumps(record, default=str))
        return record

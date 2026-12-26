"""Standardized MCP tool response and error envelopes (§10)."""
from __future__ import annotations

import uuid
from typing import Any

from ..errors import ErrorCode, QueryBridgeError


def new_query_id() -> str:
    return str(uuid.uuid4())


def format_success(
    *,
    columns: list[str],
    rows: list[list[Any]],
    query_id: str | None = None,
    elapsed_ms: float = 0.0,
    truncated: bool = False,
    truncation_reason: str | None = None,
    source_objects: list[str] | None = None,
    warnings: list[str] | None = None,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "row_count": len(rows),
        "truncated": truncated,
        "elapsed_ms": round(elapsed_ms, 2),
        "source_objects": source_objects or [],
    }
    if truncation_reason:
        meta["truncation_reason"] = truncation_reason
    if extra_metadata:
        meta.update(extra_metadata)
    return {
        "status": "success",
        "query_id": query_id or new_query_id(),
        "data": {
            "columns": columns,
            "rows": rows,
        },
        "metadata": meta,
        "warnings": warnings or [],
    }


def format_payload(
    payload: dict[str, Any],
    *,
    query_id: str | None = None,
    source_objects: list[str] | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "status": "success",
        "query_id": query_id or new_query_id(),
        "data": payload,
        "metadata": {
            "source_objects": source_objects or [],
        },
        "warnings": warnings or [],
    }


def format_error(err: Exception, *, query_id: str | None = None) -> dict[str, Any]:
    qid = query_id or new_query_id()
    if isinstance(err, QueryBridgeError):
        return {
            "status": "error",
            "query_id": qid,
            "error": {
                "code": err.code.value,
                "message": err.message,
                "retryable": err.retryable,
            },
        }
    return {
        "status": "error",
        "query_id": qid,
        "error": {
            "code": ErrorCode.INTERNAL_ERROR.value,
            "message": "An unexpected internal error occurred while handling the request.",
            "retryable": False,
        },
    }

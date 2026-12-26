"""Typed QueryBridge error hierarchy mapped to blueprint §10.2 error codes."""
from __future__ import annotations

from enum import Enum


class ErrorCode(str, Enum):
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    DATABASE_CONNECTION_ERROR = "DATABASE_CONNECTION_ERROR"
    OBJECT_NOT_FOUND = "OBJECT_NOT_FOUND"
    METADATA_NOT_AVAILABLE = "METADATA_NOT_AVAILABLE"
    INVALID_TOOL_INPUT = "INVALID_TOOL_INPUT"
    QUERY_PARSE_ERROR = "QUERY_PARSE_ERROR"
    QUERY_VALIDATION_FAILED = "QUERY_VALIDATION_FAILED"
    QUERY_TIMEOUT = "QUERY_TIMEOUT"
    RESULT_LIMIT_EXCEEDED = "RESULT_LIMIT_EXCEEDED"
    DATABASE_EXECUTION_ERROR = "DATABASE_EXECUTION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class QueryBridgeError(Exception):
    """Base error with safe user-facing message and retryability classification."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        *,
        retryable: bool = False,
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.details = details or {}

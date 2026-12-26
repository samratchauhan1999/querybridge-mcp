"""Database-agnostic adapter interface (§8.4).

Higher-level services interact exclusively with these normalized models and
never receive raw driver connections.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SchemaInfo:
    schema_name: str
    description: str | None = None


@dataclass(frozen=True)
class ObjectSummary:
    schema_name: str
    object_name: str
    object_type: str
    estimated_rows: int = 0
    total_size_bytes: int = 0
    description: str | None = None


@dataclass(frozen=True)
class ColumnInfo:
    column_name: str
    data_type: str
    ordinal_position: int
    is_nullable: bool
    column_default: str | None = None
    numeric_precision: int | None = None
    numeric_scale: int | None = None
    description: str | None = None


@dataclass(frozen=True)
class ConstraintInfo:
    constraint_name: str
    constraint_type: str  # PRIMARY KEY | FOREIGN KEY | UNIQUE
    columns: list[str]
    ref_schema: str | None = None
    ref_table: str | None = None
    ref_columns: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class IndexInfo:
    index_name: str
    definition: str


@dataclass(frozen=True)
class TableStatistics:
    schema_name: str
    object_name: str
    estimated_rows: int
    total_size_bytes: int
    table_size_bytes: int
    index_size_bytes: int
    indexes: list[IndexInfo] = field(default_factory=list)


@dataclass(frozen=True)
class QueryResult:
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    truncated: bool
    truncation_reason: str | None
    elapsed_ms: float


class DatabaseAdapter(ABC):
    """Stable read-only adapter boundary for metadata discovery and SQL execution."""

    @abstractmethod
    def check_health(self) -> dict[str, Any]:
        """Verify read-only connectivity and return non-secret runtime metadata."""

    @abstractmethod
    def list_schemas(self, allowed_schemas: tuple[str, ...]) -> list[SchemaInfo]:
        """List allowlisted schemas present in the database."""

    @abstractmethod
    def list_objects(
        self,
        schema: str,
        *,
        pattern: str | None = None,
    ) -> list[ObjectSummary]:
        """List tables/views within an allowlisted schema."""

    @abstractmethod
    def describe_object(self, schema: str, object_name: str) -> tuple[ObjectSummary, list[ColumnInfo]]:
        """Return object metadata and ordered columns."""

    @abstractmethod
    def get_constraints(self, schema: str, object_name: str) -> list[ConstraintInfo]:
        """Return declared PK, FK, and UNIQUE constraints on an object."""

    @abstractmethod
    def get_table_statistics(self, schema: str, object_name: str) -> TableStatistics:
        """Return row estimate, size breakdown, and index summary."""

    @abstractmethod
    def execute_readonly(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None,
        *,
        max_rows: int,
        max_result_bytes: int,
        timeout_seconds: int,
    ) -> QueryResult:
        """Execute one validated read-only query with bound parameters and hard limits."""

    @abstractmethod
    def explain_readonly(
        self,
        sql: str,
        params: dict[str, Any] | list[Any] | tuple[Any, ...] | None,
        *,
        timeout_seconds: int,
    ) -> dict[str, Any]:
        """Run EXPLAIN (FORMAT JSON) WITHOUT ANALYZE so no analytical query runs."""

    @abstractmethod
    def close(self) -> None:
        """Release underlying connection pool resources."""

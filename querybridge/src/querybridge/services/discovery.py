"""Schema discovery service restricted to allowlisted schemas (§5.3, §8)."""
from __future__ import annotations

from typing import Any

from ..config import Settings
from ..db.interface import DatabaseAdapter
from ..errors import ErrorCode, QueryBridgeError
from .metadata import MetadataCatalogService


class SchemaDiscoveryService:
    def __init__(
        self,
        adapter: DatabaseAdapter,
        settings: Settings,
        catalog: MetadataCatalogService,
    ) -> None:
        self._adapter = adapter
        self._settings = settings
        self._catalog = catalog

    def _ensure_allowed_schema(self, schema: str) -> str:
        norm = schema.strip().lower()
        if not norm:
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "Schema name must not be empty.")
        if norm not in self._settings.allowed_schemas:
            raise QueryBridgeError(
                ErrorCode.QUERY_VALIDATION_FAILED,
                f"Schema '{schema}' is not in the configured allowlist.",
            )
        return norm

    def list_schemas(self, name_filter: str | None = None) -> dict[str, Any]:
        schemas = self._adapter.list_schemas(self._settings.allowed_schemas)
        if name_filter:
            needle = name_filter.strip().lower()
            schemas = [s for s in schemas if needle in s.schema_name.lower()]
        return {
            "schemas": [
                {"schema_name": s.schema_name, "description": s.description}
                for s in schemas
            ],
            "allowed_schemas": list(self._settings.allowed_schemas),
        }

    def list_tables(self, schema: str, pattern: str | None = None) -> dict[str, Any]:
        norm_schema = self._ensure_allowed_schema(schema)
        sql_pattern = None
        if pattern:
            clean = pattern.strip()
            sql_pattern = clean if ("%" in clean or "_" in clean) else f"%{clean}%"
        objs = self._adapter.list_objects(norm_schema, pattern=sql_pattern)
        return {
            "schema": norm_schema,
            "objects": [
                {
                    "schema_name": o.schema_name,
                    "object_name": o.object_name,
                    "object_type": o.object_type,
                    "estimated_rows": o.estimated_rows,
                    "total_size_bytes": o.total_size_bytes,
                    "description": o.description,
                }
                for o in objs
            ],
        }

    def get_database_overview(self) -> dict[str, Any]:
        health = self._adapter.check_health()
        schemas = self._adapter.list_schemas(self._settings.allowed_schemas)
        schema_summaries = []
        total_objects = 0
        for s in schemas:
            objs = self._adapter.list_objects(s.schema_name)
            total_objects += len(objs)
            schema_summaries.append({
                "schema_name": s.schema_name,
                "description": s.description,
                "table_count": sum(1 for o in objs if o.object_type == "table"),
                "view_count": sum(1 for o in objs if o.object_type == "view"),
                "estimated_total_rows": sum(o.estimated_rows for o in objs),
                "total_size_bytes": sum(o.total_size_bytes for o in objs),
            })

        freshness: list[dict[str, Any]] = []
        if "metadata" in self._settings.allowed_schemas:
            try:
                res = self._adapter.execute_readonly(
                    "SELECT dataset_name, target_schema, target_table, source_version, "
                    "record_count, ingestion_status, ingestion_timestamp "
                    "FROM metadata.v_dataset_status ORDER BY target_schema, target_table",
                    None,
                    max_rows=200,
                    max_result_bytes=256 * 1024,
                    timeout_seconds=self._settings.query_timeout_seconds,
                )
                freshness = [dict(zip(res.columns, row)) for row in res.rows]
            except QueryBridgeError:
                freshness = []

        return {
            "database_name": health.get("database_name"),
            "read_only_mode": health.get("default_transaction_read_only"),
            "statement_timeout": health.get("statement_timeout"),
            "allowed_schemas": list(self._settings.allowed_schemas),
            "total_objects": total_objects,
            "schemas": schema_summaries,
            "dataset_freshness": freshness,
            "excluded_datasets": ["AdventureWorks 2022 (out of scope; .bak not migrated)"],
        }

    def describe_table(self, schema: str, object_name: str) -> dict[str, Any]:
        norm_schema = self._ensure_allowed_schema(schema)
        obj, cols = self._adapter.describe_object(norm_schema, object_name.strip())
        cat_info = self._catalog.lookup_table(norm_schema, obj.object_name)
        col_notes = {c["name"]: c for c in (cat_info or {}).get("columns", [])}
        return {
            "schema_name": obj.schema_name,
            "object_name": obj.object_name,
            "object_type": obj.object_type,
            "estimated_rows": obj.estimated_rows,
            "total_size_bytes": obj.total_size_bytes,
            "description": obj.description or (cat_info or {}).get("description"),
            "catalog_status": (cat_info or {}).get("status", "unknown"),
            "columns": [
                {
                    "ordinal_position": c.ordinal_position,
                    "column_name": c.column_name,
                    "data_type": c.data_type,
                    "is_nullable": c.is_nullable,
                    "column_default": c.column_default,
                    "description": c.description or col_notes.get(c.column_name, {}).get("description"),
                    "catalog_status": col_notes.get(c.column_name, {}).get("status", "unknown"),
                }
                for c in cols
            ],
            "caveats": (cat_info or {}).get("caveats", []),
        }

    def get_primary_foreign_keys(self, schema: str, object_name: str) -> dict[str, Any]:
        norm_schema = self._ensure_allowed_schema(schema)
        # Ensure object exists first
        self._adapter.describe_object(norm_schema, object_name.strip())
        constraints = self._adapter.get_constraints(norm_schema, object_name.strip())
        return {
            "schema_name": norm_schema,
            "object_name": object_name.strip(),
            "declared_constraints": [
                {
                    "constraint_name": c.constraint_name,
                    "constraint_type": c.constraint_type,
                    "columns": c.columns,
                    "ref_schema": c.ref_schema,
                    "ref_table": c.ref_table,
                    "ref_columns": c.ref_columns,
                    "provenance": "postgres_constraint",
                }
                for c in constraints
            ],
            "note": (
                "No declared PK/FK constraints exist on this raw object. "
                "Check get_table_relationships for profiling-validated logical links."
                if not constraints and norm_schema == "raw"
                else None
            ),
        }

    def get_table_relationships(self, schema: str, object_name: str) -> dict[str, Any]:
        norm_schema = self._ensure_allowed_schema(schema)
        name = object_name.strip()
        self._adapter.describe_object(norm_schema, name)

        declared = [
            {
                "direction": "outbound",
                "source_object": f"{norm_schema}.{name}",
                "source_columns": c.columns,
                "target_object": f"{c.ref_schema}.{c.ref_table}",
                "target_columns": c.ref_columns,
                "constraint_name": c.constraint_name,
                "provenance": "postgres_foreign_key",
                "status": "verified",
            }
            for c in self._adapter.get_constraints(norm_schema, name)
            if c.constraint_type == "FOREIGN KEY"
        ]
        catalog_rels = self._catalog.lookup_relationships(norm_schema, name)
        return {
            "schema_name": norm_schema,
            "object_name": name,
            "declared_relationships": declared,
            "documented_relationships": catalog_rels,
        }

    def get_table_statistics(self, schema: str, object_name: str) -> dict[str, Any]:
        norm_schema = self._ensure_allowed_schema(schema)
        stats = self._adapter.get_table_statistics(norm_schema, object_name.strip())
        return {
            "schema_name": stats.schema_name,
            "object_name": stats.object_name,
            "estimated_rows": stats.estimated_rows,
            "total_size_bytes": stats.total_size_bytes,
            "table_size_bytes": stats.table_size_bytes,
            "index_size_bytes": stats.index_size_bytes,
            "indexes": [
                {"index_name": i.index_name, "definition": i.definition}
                for i in stats.indexes
            ],
        }

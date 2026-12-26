"""Version-controlled YAML metadata catalogue service (§5.4, §9)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ..errors import ErrorCode, QueryBridgeError


class MetadataCatalogService:
    """Loads reviewed/proposed business metadata from YAML without inventing facts."""

    def __init__(self, catalog_path: Path) -> None:
        self._path = catalog_path
        self._data = self._load(catalog_path)

    @staticmethod
    def _load(path: Path) -> dict[str, Any]:
        if not path.is_file():
            raise QueryBridgeError(
                ErrorCode.CONFIGURATION_ERROR,
                f"Metadata catalog file not found: {path}",
            )
        parsed = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(parsed, dict):
            raise QueryBridgeError(
                ErrorCode.CONFIGURATION_ERROR,
                "Metadata catalog YAML must be a mapping at root level.",
            )
        return parsed

    def lookup_table(self, schema: str, table: str) -> dict[str, Any] | None:
        s, t = schema.strip().lower(), table.strip().lower()
        for entry in self._data.get("tables", []):
            if entry.get("schema", "").lower() == s and entry.get("table", "").lower() == t:
                return entry
        return None

    def lookup_relationships(self, schema: str, table: str) -> list[dict[str, Any]]:
        fq = f"{schema.strip().lower()}.{table.strip().lower()}"
        matches = []
        for rel in self._data.get("relationships", []):
            src = str(rel.get("source_object", "")).lower()
            tgt = str(rel.get("target_object", "")).lower()
            if src == fq or tgt == fq:
                matches.append(dict(rel))
        return matches

    def get_table_description(self, schema: str, table: str) -> dict[str, Any]:
        entry = self.lookup_table(schema, table)
        if entry is None:
            raise QueryBridgeError(
                ErrorCode.METADATA_NOT_AVAILABLE,
                f"No reviewed metadata description is available for '{schema}.{table}'.",
            )
        return {
            "schema": entry["schema"],
            "table": entry["table"],
            "domain": entry.get("domain"),
            "source_dataset": entry.get("source_dataset"),
            "source_version": entry.get("source_version"),
            "description": entry.get("description"),
            "status": entry.get("status", "unknown"),
            "provenance": entry.get("provenance"),
            "candidate_primary_key": entry.get("candidate_primary_key"),
            "caveats": entry.get("caveats", []),
            "columns": entry.get("columns", []),
        }

    def get_business_definitions(self, terms: list[str] | None = None) -> dict[str, Any]:
        all_defs: list[dict[str, Any]] = self._data.get("business_definitions", [])
        if not terms:
            return {"definitions": all_defs, "unmatched_terms": []}
        found: list[dict[str, Any]] = []
        seen: set[str] = set()
        unmatched: list[str] = []
        for raw_term in terms:
            needle = raw_term.strip().lower()
            hit = False
            for d in all_defs:
                haystack = " ".join([
                    str(d.get("term", "")),
                    " ".join(d.get("aliases", [])),
                    str(d.get("domain", "")),
                ]).lower()
                if needle in haystack:
                    key = str(d.get("term"))
                    if key not in seen:
                        found.append(d)
                        seen.add(key)
                    hit = True
            if not hit:
                unmatched.append(raw_term)
        return {"definitions": found, "unmatched_terms": unmatched}

    def search_catalog(self, query: str, domain: str | None = None) -> dict[str, Any]:
        needle = query.strip().lower()
        dom_filter = domain.strip().lower() if domain else None
        if not needle:
            raise QueryBridgeError(ErrorCode.INVALID_TOOL_INPUT, "Search phrase must not be empty.")

        table_hits = []
        for t in self._data.get("tables", []):
            if dom_filter and str(t.get("domain", "")).lower() != dom_filter:
                continue
            blob = " ".join([
                str(t.get("schema", "")),
                str(t.get("table", "")),
                str(t.get("domain", "")),
                str(t.get("description", "")),
                " ".join(t.get("caveats", [])),
                " ".join(f"{c.get('name', '')} {c.get('description', '')}" for c in t.get("columns", [])),
            ]).lower()
            if needle in blob:
                table_hits.append({
                    "object": f"{t['schema']}.{t['table']}",
                    "domain": t.get("domain"),
                    "description": t.get("description"),
                    "status": t.get("status", "unknown"),
                })

        def_hits = []
        for d in self._data.get("business_definitions", []):
            if dom_filter and str(d.get("domain", "")).lower() != dom_filter:
                continue
            blob = " ".join([
                str(d.get("term", "")),
                " ".join(d.get("aliases", [])),
                str(d.get("definition", "")),
                str(d.get("formula", "")),
            ]).lower()
            if needle in blob:
                def_hits.append(d)

        rel_hits = []
        for r in self._data.get("relationships", []):
            if dom_filter and str(r.get("domain", "")).lower() != dom_filter:
                continue
            blob = " ".join([
                str(r.get("source_object", "")),
                str(r.get("target_object", "")),
                str(r.get("join_condition", "")),
                str(r.get("notes", "")),
            ]).lower()
            if needle in blob:
                rel_hits.append(r)

        return {
            "query": query,
            "domain_filter": domain,
            "tables": table_hits,
            "business_definitions": def_hits,
            "relationships": rel_hits,
        }

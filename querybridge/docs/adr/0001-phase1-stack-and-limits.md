# ADR 0001 — Phase 1 Implementation Stack, Guardrails, and Metadata Decisions

**Status:** Accepted (Phase 1 baseline)  
**Date:** 2026-12-26

## Decisions

1. **Package layout:** New top-level `querybridge/` package using `src/` layout and isolated `.venv`, keeping `MCP_Database_Project/` strictly for datasets, ingestion scripts, and profiling docs.
2. **MCP SDK & Transport:** Official `mcp` Python SDK (`FastMCP`) over STDIO (`stdout` strictly reserved for MCP JSON-RPC; audit/diagnostic logs go exclusively to `stderr`).
3. **PostgreSQL driver & metadata catalog queries:** `psycopg` v3 with `psycopg_pool` using the existing read-only `querybridge_mcp_ro` role. Constraints are queried from `pg_catalog.pg_constraint` rather than `information_schema.table_constraints` because PostgreSQL hides constraints from non-owner read-only roles in `information_schema`.
4. **Allowed schemas:** `raw` and `metadata` initially (`staging` excluded; `curated` excluded until populated).
5. **SQL policy parser:** `sqlglot` with `read="postgres"` dialect. Permits single-statement `SELECT` and read-only `WITH ... SELECT` CTEs; rejects DDL, DML, COPY, transaction control, multiple statements, non-allowlisted schemas, and unsafe functions (`pg_sleep`, `pg_read_file`, `dblink`, `lo_*`, etc.). Fails closed on parse uncertainty.
6. **Row, byte, and timeout limits (Trade-off note):** Although the user requested "no limit", architecture blueprint §3.9, §5.7, and §11.2 explicitly mandate server-enforced timeout, row, and response-size limits to prevent memory exhaustion and LLM context crashes (e.g., `SELECT * FROM raw.paysim_transactions` is 6.36M rows). Defaults are therefore set generously and configurable via `.env`:
   - `QUERYBRIDGE_QUERY_TIMEOUT_SECONDS=15` (matches PostgreSQL `querybridge_mcp_ro` role timeout)
   - `QUERYBRIDGE_MAX_ROWS=5000` (configurable up to `50000`)
   - `QUERYBRIDGE_MAX_RESULT_BYTES=2097152` (2 MiB JSON cap)
   - Whenever capped, `metadata.truncated = true` and `truncation_reason` are returned explicitly so completeness is never overstated.
7. **Metadata & proposed business definitions:** Because exact business metric definitions (e.g., Olist revenue basis, HR attrition status filter, PaySim `isFraud` vs `isFlaggedFraud`, default Support ticket snapshot) have not yet been formally signed off by the business owner, they are stored in `catalog/catalog.yaml` with `status: "proposed"` rather than `"verified"`. Business tools return explicit formulas and component totals instead of hiding assumptions.
8. **Relationships without declared FKs:** M1 discovery confirmed `raw.*` tables currently have zero declared PostgreSQL PK/FK constraints. Relationships in `catalog/catalog.yaml` are therefore explicitly labeled `provenance: "validated_by_profiling"` (never `postgres_foreign_key`).

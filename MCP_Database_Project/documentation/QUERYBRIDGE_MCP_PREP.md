# QueryBridge MCP Integration Preparation

## 1. Architecture principles
QueryBridge should treat PostgreSQL as one pluggable adapter alongside future SQL Server and DuckDB adapters:

```text
AI Client  ──▶  QueryBridge MCP Server  ──▶  DB Adapter Interface
                                                ├── PostgresAdapter (read-only)
                                                ├── DuckDBAdapter   (local analytical / dev)
                                                └── SqlServerAdapter (AdventureWorks direct)
```

## 2. Database-side contract provided here
- **Logical layer separation**: `raw` (untouched source), `staging` (validation), `curated` (approved business views/tables), `metadata` (operational & introspection views).
- **Schema discovery views** (defined in [04_metadata_views.sql](../sql/04_metadata_views.sql)):
  - `metadata.v_tables`: schema, table, object type, estimated row count, size, description
  - `metadata.v_columns`: exact column names, types, precision/scale, nullability, descriptions
  - `metadata.v_foreign_keys`: validated FK relationships (once constraints are applied after verification)
  - `metadata.v_dataset_status`: latest ingestion status, checksum, source version, record count per table

## 3. Recommended MCP tool surface (dataset-agnostic)
1. `list_schemas()` — returns accessible schemas (`curated`, `raw`, `metadata`).
2. `list_tables(schema)` — queries `metadata.v_tables` with descriptions & size hints.
3. `describe_table(schema, table)` — queries `metadata.v_columns` plus validated PK/FK metadata.
4. `get_relationships(schema, table)` — returns declared & documented relationships.
5. `execute_readonly_query(sql, params, limit, offset)` — runs parameterized read-only SQL with hard row cap and timeout.
6. `get_dataset_freshness()` — queries `metadata.v_dataset_status` so the AI knows data currency and source versions.

## 4. Security & operational guardrails
Already configured in [03_roles_and_security.sql](../sql/03_roles_and_security.sql):
- **Separate accounts**: `querybridge_ingest` (RW, used only by ETL/ingestion scripts) vs. `querybridge_mcp_ro` (RO, used only by MCP server runtime).
- **Read-only enforcement**: `default_transaction_read_only = on` at the PostgreSQL role level.
- **Query timeouts**: `statement_timeout = '15s'`, `lock_timeout = '5s'`, `idle_in_transaction_session_timeout = '30s'`.
- **Schema boundary**: `querybridge_mcp_ro` has `SELECT` only on `raw`, `curated`, and `metadata` (not `staging`).
- **No hardcoded secrets**: Connection settings come from environment variables (see [scripts/.env.example](../scripts/.env.example)).

Additional application-layer requirements for the MCP server:
- Use parameterized queries (`$1`, `$2`, ... / `%s`) — never string-interpolate LLM values.
- Enforce a default/max `LIMIT` (e.g., default 100 rows, max 1,000 rows) and cursor/offset pagination.
- Reject multi-statement queries and DDL/DML keywords before execution as defense-in-depth.
- Log executed queries (sanitized), execution time, row count, and caller identity.
- Return structured JSON with column names, types, rows, `truncated`, `row_count`, and `execution_ms`.

## 5. Indexing considerations (add after baseline loading & profiling)
Large tables (`raw.paysim_transactions` 6.36M rows, `raw.nyc_taxi_trips` 3.48M rows, `raw.olist_geolocation` 1.00M rows) will benefit from targeted indexes once real MCP query patterns are observed, e.g.:
- `raw.paysim_transactions`: `(type, step)`, `(is_fraud)` / `("isFraud")`, `("nameOrig")`, `("nameDest")`
- `raw.nyc_taxi_trips`: `(tpep_pickup_datetime)`, `("PULocationID")`, `("DOLocationID")`
- `raw.olist_orders`: `(order_purchase_timestamp)`, `(customer_id)`, `(order_status)`
- `raw.support_tickets_v5`: GIN index on `to_tsvector('simple', coalesce(subject,'') || ' ' || coalesce(body,''))` for full-text ticket search

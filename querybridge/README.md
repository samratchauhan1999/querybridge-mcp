# QueryBridge MCP Server (Phase 1)

Model-independent, strictly read-only MCP server over **STDIO** providing controlled access to the five datasets in PostgreSQL `querybridge_dev` (Olist, IBM HR fictional sample, PaySim, Customer Support ticket snapshots, NYC Yellow Taxi Jan 2025).

> **Scope:** Phase 1 validates QueryBridge directly inside **Claude Desktop**. No Grok API key, no chatbot UI, and no AdventureWorks database are included.

## Quick Start

### 1. Environment & Dependencies
```bash
cd "/Users/samratchauhan/Projects/QueryBridge MCP/querybridge"
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

### 2. Local Configuration
Copy `.env.example` to `.env` (gitignored, never commit secrets) and fill in `QUERYBRIDGE_DB_PASSWORD` for the read-only role `querybridge_mcp_ro`:
```bash
cp .env.example .env
```

### 3. Run Tests
```bash
# Unit + SQL policy/security tests (no DB required)
.venv/bin/pytest -v -m "not integration"

# Full suite including live PostgreSQL integration & MCP tool registration
.venv/bin/pytest -v
```

### 4. Configure Claude Desktop (Phase 1)
Add the following entry to `~/Library/Application Support/Claude/claude_desktop_config.json` (merge into existing `mcpServers` if present), then restart Claude Desktop:

```json
{
  "mcpServers": {
    "querybridge": {
      "command": "/Users/samratchauhan/Projects/QueryBridge MCP/querybridge/.venv/bin/querybridge",
      "env": {
        "QUERYBRIDGE_LOG_LEVEL": "INFO"
      }
    }
  }
}
```
`querybridge` loads credentials from `querybridge/.env` automatically so you do **not** need to paste passwords into `claude_desktop_config.json`.

### 5. Representative Validation Prompts in Claude Desktop (M7)
1. *Which five product categories in Olist have the highest total item value?*
2. *How many Olist orders were delivered in January 2018?*
3. *What is the employee count by department in the HR dataset?*
4. *How does attrition vary by department in the HR dataset?*
5. *What proportion of PaySim transactions are labelled fraudulent by transaction type?*
6. *Find 5 high-priority English support tickets mentioning invoice or refund.*
7. *Which 5 pickup zones had the most NYC Yellow Taxi trips on January 1, 2025?*

## Exposed Tools (21 read-only tools)
- **Discovery:** `list_schemas`, `list_tables`, `get_database_overview`
- **Inspection:** `describe_table`, `get_primary_foreign_keys`, `get_table_relationships`, `get_table_statistics`
- **Metadata:** `search_metadata_catalog`, `get_table_description`, `get_business_definitions`
- **Controlled SQL:** `validate_sql_query`, `execute_readonly_query`, `explain_query`
- **Business Tools (proposed definitions noted in outputs):** `get_sales_summary`, `get_top_product_categories`, `get_employee_count`, `get_attrition_summary`, `get_fraud_transaction_summary`, `search_customer_tickets`, `get_taxi_demand_by_location`, `get_taxi_demand_by_time`

## Security Guardrails & Caveats
- Strictly read-only: enforced at **both** QueryBridge (`sqlglot` AST allowlist + single-statement + parameter binding + schema allowlist `raw,metadata`) and PostgreSQL (`querybridge_mcp_ro` role with `default_transaction_read_only = on`, `statement_timeout = 15s`, `lock_timeout = 5s`).
- Server-enforced result caps (`QUERYBRIDGE_MAX_ROWS=5000`, `QUERYBRIDGE_MAX_RESULT_BYTES=2097152`) protect LLM context and host memory — see [ADR 0001](docs/adr/0001-phase1-stack-and-limits.md).
- Diagnostics and audit events go exclusively to `stderr` (privacy-preserving SHA-256 SQL fingerprints + secret redaction).
- Business metric formulas in [catalog/catalog.yaml](catalog/catalog.yaml) are marked `proposed` until formally signed off.
- Not yet multi-user or externally hosted (Phase 2 scope).

## Troubleshooting
- **`Missing required database password`**: Ensure `querybridge/.env` exists and defines `QUERYBRIDGE_DB_PASSWORD`.
- **PostgreSQL connection refused**: Confirm PostgreSQL 19 is running (`127.0.0.1:5432`).
- **Claude Desktop doesn't show tools**: Check Claude Desktop MCP logs under `~/Library/Logs/Claude/` and confirm the binary path matches `.venv/bin/querybridge`.

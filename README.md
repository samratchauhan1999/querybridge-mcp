# QueryBridge

A model-independent, strictly read-only **Model Context Protocol (MCP)** platform that lets AI applications safely query business data in PostgreSQL using natural language.

QueryBridge covers **two phases** in one clean monorepo:
- **Phase 1 (Complete):** Local/remote QueryBridge MCP server (**21 read-only tools**) + thin zero-DB-credential `.mcpb` relay for **Claude Desktop**.
- **Phase 2 (Prototype Complete, M8–M10):** Standalone web chatbot (**FastAPI + Snow UI**) with a **provider-neutral LLM adapter** (Groq, xAI Grok, or any OpenAI-compatible API) connecting strictly through MCP.

> See [QueryBridge_Low_Level_System_Architecture.md](QueryBridge_Low_Level_System_Architecture.md) (`v1.1`) for the full blueprint, contracts, security model, and milestone evidence.

---

## System Architecture

```mermaid
flowchart TB
    subgraph P1["Phase 1 — Claude Desktop"]
        U1[User] --> CD[Claude Desktop]
        CD <-->|"STDIO"| RELAY["querybridge-client (.mcpb relay)<br/>NO DB creds · NO DB drivers<br/>auto-starts local HTTP on demand"]
    end

    subgraph P2["Phase 2 — Standalone Web App (querybridge-app)"]
        U2[User] --> UI["Web Chat UI (Snow Day / Night Snow)<br/>FastAPI static SPA · zero keys in browser"]
        UI <-->|"HTTP /api/*"| API[FastAPI Backend]
        API <--> SESS[("SQLite Sessions<br/>data/sessions.db")]
        API --> ORCH[Bounded Tool Orchestrator]
        ORCH <--> LLM["LLM Provider Adapter<br/>(Groq · xAI Grok · OpenAI-compat)"]
        ORCH --> MCPC["MCP Streamable HTTP Client<br/>(isolated child on :8766 by default)"]
    end

    RELAY <-->|"Streamable HTTP + Bearer Token<br/>127.0.0.1:8765"| QB
    MCPC <-->|"Streamable HTTP + Bearer Token<br/>127.0.0.1:8766 (or remote URL)"| QB

    subgraph QB["QueryBridge MCP Server (querybridge)"]
        AUTH["Hashed Bearer Auth + Rate Limiter<br/>+ Caller Audit Attribution"] --> REG["21 Read-Only MCP Tools"]
        REG --> DISC["Discovery & Metadata<br/>(pg_catalog + YAML catalog)"]
        REG --> BIZ["8 Predefined Business Tools"]
        REG --> POLICY["SQLGlot AST Policy Validator<br/>(SELECT / CTE · single-stmt · allowlist)"]
        BIZ --> POLICY
        POLICY --> EXEC["Read-Only Executor<br/>(15s timeout · row/byte caps · audit log)"]
    end

    EXEC -->|"psycopg3 pool · querybridge_mcp_ro<br/>default_transaction_read_only = on"| PG[("PostgreSQL 19<br/>querybridge_dev (1.3 GB)")]

    PG --> D1["Olist E-Commerce (9 tbl · 1.55M rows)"]
    PG --> D2["IBM HR Fictional (1 tbl · 1.47K rows)"]
    PG --> D3["PaySim Fraud (1 tbl · 6.36M rows)"]
    PG --> D4["Support Tickets (5 snapshots · 67.9K rows)"]
    PG --> D5["NYC Yellow Taxi Jan 2025 (2 tbl · 3.48M rows)"]
```

### Key Architectural Boundaries
- **Zero direct DB access from clients:** Neither Claude Desktop's `.mcpb` relay nor the Phase 2 web app imports `psycopg` or holds PostgreSQL credentials. Everything passes through QueryBridge MCP.
- **Defense-in-depth read-only security:** Enforced simultaneously by SQLGlot AST allowlisting, schema allowlist (`raw,metadata`), parameter binding, server-side timeouts/caps, and PostgreSQL's `querybridge_mcp_ro` role.
- **Zero Phase 1 / Phase 2 collision:** Phase 2 spawns its own isolated ephemeral `querybridge-http` on port `8766` with an in-memory random Bearer token (never modifying `querybridge/.env` or colliding with Claude Desktop on `8765`).

---

## Repository Map

| Folder / File | Purpose |
|---|---|
| [`MCP_Database_Project/`](MCP_Database_Project) | Dataset downloader, read-only DuckDB/PyArrow profiler, PostgreSQL DDL (`01`–`05`), bulk `COPY` loader, ER diagram, data dictionaries, and data-quality recommendations. |
| [`querybridge/`](querybridge) | **Phase 1 MCP server:** STDIO (`querybridge`) + Streamable HTTP (`querybridge-http`) + token generator (`querybridge-token`), YAML metadata catalog, ADRs (`0001`, `0002`), and **47 pytest tests**. |
| [`querybridge-client/`](querybridge-client) | **Thin `.mcpb` relay:** 4-file STDIO-to-HTTP bridge for Claude Desktop with zero DB credentials and automatic local `querybridge-http` start/stop. |
| [`querybridge-app/`](querybridge-app) | **Phase 2 web app:** FastAPI backend, provider-neutral LLM adapter (`groq` / `grok` / custom), SQLite session store, bounded orchestrator, and Night Snow / Snow Day web UI. |
| [`QueryBridge_Low_Level_System_Architecture.md`](QueryBridge_Low_Level_System_Architecture.md) | Complete low-level architecture blueprint (`v1.1`). |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Automated unit, SQL-policy security, and frontend JS syntax checks. |

---

## Datasets in Scope (`querybridge_dev`)

| Domain | Source | Tables (`raw.*`) | Rows | Notes |
|---|---|---|---:|---|
| E-Commerce | Olist Brazilian E-Commerce | 9 | 1,550,922 | Core FKs validated (0 orphans); raw typo columns preserved (`product_name_lenght`) |
| HR | IBM HR Analytics | 1 | 1,470 | Fictional sample data; UTF-8 BOM stripped in-stream on load |
| Finance | PaySim | 1 | 6,362,620 | Synthetic mobile-money log; `isFraud` = 8,213, `isFlaggedFraud` = 16 |
| Support | Multilingual Support Tickets | 5 | 67,890 | Kept as 5 separate snapshot tables (schemas & priority levels differ) |
| Mobility | NYC Yellow Taxi (Jan 2025) | 2 | 3,475,491 | Includes 22 pickups & 1,811 dropoffs outside Jan 2025 (preserved raw) |

> **Excluded:** AdventureWorks 2022 `.bak` requires Microsoft SQL Server restoration and is intentionally excluded from PostgreSQL migration.  
> Raw files (`906 MB`) are **not** stored in git — fetch them with `MCP_Database_Project/download_datasets.py`.

---

## Run It in Minutes (Fresh Machine)

### Prerequisites
- Python **3.11+** (tested on Python 3.14)
- **PostgreSQL 19** running on `127.0.0.1:5432`
- **`uv`** (for Claude Desktop `.mcpb` extensions)
- Optional: Node/`npx` (only if repacking `.mcpb`)

---

### Step 1 — Download & Load Datasets into PostgreSQL

```bash
cd MCP_Database_Project

# 1. Download raw datasets (direct URLs + public Kaggle endpoints)
python3 download_datasets.py

# 2. Profile raw files (read-only; generates profiling/profile_summary.json)
python3 profiling/profile_datasets.py

# 3. Create database & configure credentials (NEVER commit scripts/.env)
createdb -h 127.0.0.1 -U postgres querybridge_dev
cp scripts/.env.example scripts/.env
# Edit scripts/.env with your local PGPASSWORD and MCP_PGPASSWORD

# 4. Initialize schemas, raw tables, read-only role, metadata views & bulk-load via COPY
PGUSER=postgres python3 scripts/ingest_to_postgres.py --init-db

# 5. Validate row counts, PKs, FKs, and baseline anomalies
PGUSER=postgres python3 scripts/validate_postgres.py
```

Set `LOGIN` + password on `querybridge_mcp_ro` (matching `MCP_PGPASSWORD`):
```bash
psql -h 127.0.0.1 -U postgres -d querybridge_dev \
  -c "ALTER ROLE querybridge_mcp_ro WITH LOGIN;" -c "\password querybridge_mcp_ro"
```

---

### Step 2 — Set Up Phase 1 MCP Server (`querybridge`)

```bash
cd ../querybridge
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

cp .env.example .env
# Edit .env: set QUERYBRIDGE_DB_PASSWORD to querybridge_mcp_ro's password

# Generate a revocable access token for Claude Desktop
.venv/bin/querybridge-token samrat
# -> Paste ONLY the printed "samrat:<64-char-hash>" into QUERYBRIDGE_API_TOKENS in .env
# -> Save the "qbt_..." token to enter once inside Claude Desktop
```

Run tests:
```bash
.venv/bin/pytest -v -m "not integration"   # 39 unit & SQL security tests (no DB required)
.venv/bin/pytest -v                        # All 47 tests including live PostgreSQL 19
```

---

### Step 3 — Connect Claude Desktop (Zero DB Details)

Download **`querybridge-client-0.2.0.mcpb`** from this repo's **GitHub Releases** (or pack it locally from `querybridge-client/`):

```bash
npx --yes @anthropic-ai/mcpb pack querybridge-client querybridge/dist/querybridge-client-0.2.0.mcpb
```

1. Double-click `querybridge-client-0.2.0.mcpb` (or drag into **Claude Desktop → Settings → Extensions**).
2. Enter only **2 fields** (no PostgreSQL details):
   - **QueryBridge Endpoint URL:** `http://127.0.0.1:8765/mcp` *(or your remote `https://.../mcp` URL)*
   - **Access Token:** your `qbt_...` token from Step 2 (stored in OS Keychain)
3. Click **Save** and toggle **Enabled**.

**How local lifecycle works:** When Claude Desktop connects, `querybridge-client` automatically checks `http://127.0.0.1:8765/health`, starts `querybridge-http` as a child process if it isn't running, and stops it cleanly when you quit Claude Desktop (no permanent background service needed). For remote `https://` URLs, local auto-start is skipped automatically.

---

### Step 4 — Run Phase 2 Standalone Web Chatbot (`querybridge-app`)

```bash
cd ../querybridge-app
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

cp .env.example .env
# Edit .env with your LLM provider key (see below)

# Start the web app
.venv/bin/querybridge-app
```

Open **http://127.0.0.1:8080** in your browser.

#### Choosing an LLM Provider (`querybridge-app/.env`)
- **xAI Grok (`xai-...` key):**
  ```env
  LLM_PROVIDER=grok
  XAI_API_KEY=<your-xai-key>
  XAI_BASE_URL=https://api.x.ai/v1
  XAI_MODEL=grok-3-mini
  ```
- **Groq Cloud (`gsk_...` key):**
  ```env
  LLM_PROVIDER=groq
  GROQ_API_KEY=<your-gsk-key>
  GROQ_BASE_URL=https://api.groq.com/openai/v1
  GROQ_MODEL=openai/gpt-oss-120b
  ```
  > Make sure the selected model is enabled under **Groq Console → Settings → Project Limits**. Note that Groq's free tier enforces **8,000 tokens/minute**, so very large multi-step questions may trigger automatic `Retry-After` backoff.
- **Connect Phase 2 to an external QueryBridge HTTP server (optional):**
  ```env
  QUERYBRIDGE_MCP_URL=https://<your-host>/mcp
  QUERYBRIDGE_MCP_TOKEN=<qbt_token>
  ```
  Leave both blank to auto-spawn an isolated local `querybridge-http` on `127.0.0.1:8766`.

---

## Sharing With Pilot Users ($0 Option)

To let others use `querybridge-client-0.2.0.mcpb` with **zero DB details** and no paid cloud:
1. Generate a unique token per pilot user: `querybridge/.venv/bin/querybridge-token alice`
2. Add their hash to `QUERYBRIDGE_API_TOKENS` in `querybridge/.env`.
3. Expose **only** port `8765` (never PostgreSQL `5432`) via a free HTTPS tunnel:
   - `cloudflared tunnel --url http://127.0.0.1:8765` (add `*.trycloudflare.com` to `QUERYBRIDGE_ALLOWED_HOSTS`)
   - or `tailscale funnel 8765` (add `*.ts.net` to `QUERYBRIDGE_ALLOWED_HOSTS`)
4. Share `querybridge-client-0.2.0.mcpb`, the `https://.../mcp` URL, and their personal `qbt_...` token.

Full details: [querybridge/docs/REMOTE_ENDPOINT_SETUP.md](querybridge/docs/REMOTE_ENDPOINT_SETUP.md)

---

## Exposed MCP Tools (21 Read-Only)

- **Discovery:** `list_schemas`, `list_tables`, `get_database_overview`
- **Inspection:** `describe_table`, `get_primary_foreign_keys`, `get_table_relationships`, `get_table_statistics`
- **Metadata:** `search_metadata_catalog`, `get_table_description`, `get_business_definitions`
- **Controlled SQL:** `validate_sql_query`, `execute_readonly_query`, `explain_query` *(no `ANALYZE`)*
- **Business Tools:** `get_sales_summary`, `get_top_product_categories`, `get_employee_count`, `get_attrition_summary`, `get_fraud_transaction_summary`, `search_customer_tickets`, `get_taxi_demand_by_location`, `get_taxi_demand_by_time`

---

## Current Status & Next Steps (M11)

- **Phase 1 (M0–M7):** Complete & verified (47/47 pytest + live Claude Desktop validation).
- **Phase 2 (M8–M10):** Local single-user prototype complete (FastAPI + provider-neutral adapter + SQLite sessions + Snow Day / Night Snow UI + live MCP E2E tests).
- **Pending (M11):** Multi-user authentication, RBAC/dataset-level authorization, formal sign-off on `proposed` metric definitions in `querybridge/catalog/catalog.yaml`, centralized observability, HTTPS deployment, and load testing.

**Security reminder:** Do not expose `querybridge-app` directly to the public internet until M11 authentication and authorization are implemented.

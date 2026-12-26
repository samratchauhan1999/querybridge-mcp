# QueryBridge Phase 1 — Milestone & Validation Report

**Date:** 2026-12-26  
**Scope:** Phase 1 local MCP server validation (`querybridge_dev`, 5 domains, AdventureWorks excluded).

## Milestones Completed

| Milestone | Status | Evidence |
|---|---|---|
| M0 — Inspect | Done | Python 3.14.0, PostgreSQL 19 live, `Claude.app` installed, `.env.example` reset to blank placeholders |
| M1 — Discover | Done | [discovery_inventory.json](discovery_inventory.json) (4 schemas inspected, 25 objects in `raw`+`metadata`, 263 columns, 7 indexes; caught `information_schema` non-owner constraint quirk → switched to `pg_catalog.pg_constraint`) |
| M2 — Foundation | Done | `config.py`, `errors.py`, `logging_audit.py`, `db/interface.py`, `db/postgres.py`, [ADR 0001](adr/0001-phase1-stack-and-limits.md) |
| M3 — MCP & Discovery | Done | `server.py` (STDIO, 21 read-only tools), `services/discovery.py` |
| M4 — Metadata | Done | [catalog/catalog.yaml](../catalog/catalog.yaml) + `services/metadata.py` (all 5 domains; unapproved formulas marked `proposed`) |
| M5 — Query Engine | Done | `services/sql_policy.py` (SQLGlot AST, fail-closed) + `services/executor.py` (`EXPLAIN` without `ANALYZE`, truncation flags, audit logs) |
| M6 — Business Tools | Done | `services/business_queries.py` (all 8 §6 Category 5 tools, parameterized, routed through `QueryExecutionService`) |
| M7 — Claude Desktop | **Done** | Verified live in Claude Desktop via `querybridge-client-0.2.0.mcpb` (zero DB credentials, on-demand local `querybridge-http` auto-start/stop, hashed Bearer token auth, all 21 tools active). Confirmed working by user on 2026-12-26. |

## Additional Approved Extension (ADR 0002)
- `querybridge-http`: Streamable HTTP server (`127.0.0.1:8765`) with hashed per-user Bearer token auth, rate limiting, `caller` audit attribution, and minimal `/health`.
- `querybridge-client-0.2.0.mcpb` (4.1 KB, 4 files): thin zero-DB-credential relay with safe local auto-start/auto-stop (no permanent `launchd` background service; `https://` remote URLs skip auto-start).
- Test suite: **47 passed, 0 failed** (`pytest -v querybridge/tests`).

## Phase 1 Acceptance Status: **COMPLETE**

## Test Results
- `pytest -v querybridge/tests` → **43 passed, 0 failed (2.03s)**
  - Unit & metadata/audit/config: **5 passed**
  - SQL policy & security rejection matrix: **34 passed** (DML, DDL, multi-statement, CTE-with-DELETE, `FOR UPDATE`/`SHARE`, `pg_sleep`, `pg_read_file`, `current_setting`, `dblink`, `pg_catalog`, `information_schema`, `staging`, `public`, unqualified tables, cross-DB refs, `SELECT INTO`, param mismatches, oversized SQL)
  - Live PostgreSQL 19 integration (read-only `querybridge_mcp_ro`): **4 passed** (discovery across 18 tables, all 5 datasets & 7 representative questions, truncation + `EXPLAIN` + SQL injection safety, all 21 MCP tools registered with `readOnlyHint=True`)

## Known Gaps / Open Items Before Phase 2
1. **Business metric sign-off:** Metric definitions in `catalog/catalog.yaml` remain `proposed` pending user review (plain-English options shared in handover summary).
2. **Claude Desktop manual check (M7):** Merge the snippet from [README.md](../README.md) into `~/Library/Application Support/Claude/claude_desktop_config.json`, restart Claude Desktop, and run the 7 sample prompts.
3. **Result caps trade-off:** See [ADR 0001](adr/0001-phase1-stack-and-limits.md) — configurable server-side caps (`5000` rows / `2 MiB` / `15s`) remain enforced per blueprint §3.9 & §11.2.
4. **No Phase 2 code started:** Grok API adapter, backend API, session store, auth/RBAC, and chatbot UI remain strictly deferred until Phase 1 acceptance.

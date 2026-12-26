# ADR 0002 — Remote Streamable HTTP Endpoint & Thin Client `.mcpb` Relay

**Status:** Accepted (User-approved extension beyond Phase 1 STDIO-only)  
**Date:** 2026-12-26

## Context
End users installing a `.mcpb` extension in Claude Desktop should **never** enter or possess PostgreSQL credentials (`host`, `port`, `db_name`, `db_user`, `db_password`). Embedding DB credentials inside a `.mcpb` archive violates blueprint §1.1 #6 and §11.4 because `.mcpb` is a plain ZIP archive.

## Decision
1. Keep **all PostgreSQL credentials** strictly server-side inside `querybridge/.env` on the QueryBridge host machine.
2. Add an optional **Streamable HTTP** server entry point (`querybridge-http`) reusing the exact same `AppContainer`, 21 tools, `sqlglot` policy validator, read-only `querybridge_mcp_ro` role, and audit logger as STDIO mode.
   - Binds to `127.0.0.1:8765` by default (never exposes PostgreSQL `5432`).
   - Requires hashed per-user **Bearer access tokens** (`QUERYBRIDGE_API_TOKENS=user:sha256_hex,...`), compared with `hmac.compare_digest`.
   - Enforces sliding-window per-caller rate limiting (`QUERYBRIDGE_RATE_LIMIT_PER_MIN=60`).
   - Attributes audit log records with `caller` via `ContextVar`.
   - Exposes unauthenticated `/health` returning only `{"status":"ok","service":"querybridge"}`.
3. Provide a **thin client `.mcpb` relay** (`querybridge-client-0.1.0.mcpb`) containing **zero** DB drivers (`psycopg`), **zero** `sqlglot`, **zero** DB details, and **zero** secrets. It only forwards MCP calls (`list_tools`, `call_tool`) over HTTPS to the QueryBridge endpoint using a revocable per-user access token stored in the OS keychain.
4. For zero-cost ($0) pilot sharing without paid cloud services, expose only `127.0.0.1:8765` via a free HTTPS tunnel (Cloudflare Tunnel `cloudflared` or Tailscale Funnel).
5. Note: STDIO mode (`querybridge`) remains 100% intact for local single-user use.

## Trade-offs & Security Notes
- Free tunnel on a laptop requires the host machine to stay awake/online during pilot sessions.
- Do **not** disable Bearer auth even on a temporary tunnel URL.
- For multi-user production later, replace static hashed tokens with full OAuth/SSO and centralized rate limiting/observability.

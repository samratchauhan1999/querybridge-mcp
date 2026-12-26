# QueryBridge Phase 2 — Standalone Chatbot (`querybridge-app`)

Isolated standalone web chatbot built on **FastAPI + HTML/CSS/JS** with a **provider-neutral LLM adapter** (supports **xAI Grok**, **Groq**, and any OpenAI-compatible API).

> **Phase 1 stays completely untouched:** `querybridge/`, `querybridge-client/`, `querybridge/.env`, and Claude Desktop (`127.0.0.1:8765`) are never modified. By default, `querybridge-app` spawns its own isolated ephemeral `querybridge-http` child process on `127.0.0.1:8766` using an in-memory random Bearer token and cleans it up on exit.

## Quick Start

```bash
cd "/Users/samratchauhan/Projects/QueryBridge MCP/querybridge-app"
.venv/bin/querybridge-app
```
Open **http://127.0.0.1:8080** in your browser.

## Switching LLM Providers (No Code Changes)
Edit `querybridge-app/.env`:

- **Groq (`gsk_...` key):**
  ```env
  LLM_PROVIDER=groq
  GROQ_API_KEY=<your-gsk-key>
  GROQ_BASE_URL=https://api.groq.com/openai/v1
  GROQ_MODEL=openai/gpt-oss-120b
  ```
  *(Make sure the chosen model is enabled in Groq Console → Settings → Project Limits.)*

- **xAI Grok (`xai-...` key):**
  ```env
  LLM_PROVIDER=grok
  XAI_API_KEY=<your-xai-key>
  XAI_BASE_URL=https://api.x.ai/v1
  XAI_MODEL=grok-3-mini
  ```

- **Connect to a remote QueryBridge HTTP endpoint (optional):**
  ```env
  QUERYBRIDGE_MCP_URL=https://<tunnel>/mcp
  QUERYBRIDGE_MCP_TOKEN=<qbt_token>
  ```

## Running Tests
```bash
# Unit tests only
.venv/bin/pytest -v -m "not integration"

# Full suite including live FastAPI -> MCP -> PostgreSQL 19 E2E
.venv/bin/pytest -v
```

## Phase 2 Status Notes
- **M8 / M9 / M10 prototype complete:** Backend API, provider-neutral adapter, SQLite session store, isolated MCP HTTP client, bounded orchestrator, and modern dark-mode web UI with XSS-safe Markdown tables & tool-call traces.
- **M11 still pending:** Multi-user authentication, RBAC/dataset authorization, HTTPS deployment, centralized observability, and load testing. Do not expose this single-user prototype publicly without M11 hardening.

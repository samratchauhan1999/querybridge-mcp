# Remote QueryBridge Endpoint + Thin `.mcpb` Relay Guide ($0 Setup)

This setup keeps **all PostgreSQL credentials strictly inside `querybridge/.env`** on your host machine. Pilot users install a tiny **`querybridge-client-0.1.0.mcpb`** containing **zero** DB details, **zero** DB drivers, and **zero** secrets.

```text
Pilot User's Claude Desktop
  └── querybridge-client-0.1.0.mcpb (ONLY URL + personal access token)
          │  HTTPS
          ▼
   Cloudflare Tunnel or Tailscale Funnel ($0)
          │  localhost only
          ▼
   querybridge-http (127.0.0.1:8765) — holds querybridge/.env + auth + SQLGlot
          │  localhost only (never exposed externally)
          ▼
   PostgreSQL 19 (querybridge_dev)
```

## 1. Generate a revocable access token (server side)
```bash
cd "/Users/samratchauhan/Projects/QueryBridge MCP/querybridge"
.venv/bin/querybridge-token alice
```
- Hand the printed `qbt_...` token to **alice** once.
- Paste **only the hashed entry** (`alice:<sha256_hex>`) into `querybridge/.env` under `QUERYBRIDGE_API_TOKENS=...` (comma-separate multiple users).
- To revoke alice later, simply remove `alice:...` from `QUERYBRIDGE_API_TOKENS` and restart `querybridge-http`.

## 2. Start the QueryBridge HTTP endpoint (localhost only)
In `querybridge/.env`, also set `QUERYBRIDGE_ALLOWED_HOSTS` to include your tunnel domain when using a tunnel, e.g.:
```env
QUERYBRIDGE_HTTP_HOST=127.0.0.1
QUERYBRIDGE_HTTP_PORT=8765
QUERYBRIDGE_API_TOKENS=alice:<sha256_hex>
QUERYBRIDGE_RATE_LIMIT_PER_MIN=60
QUERYBRIDGE_ALLOWED_HOSTS=127.0.0.1:*,localhost:*,*.trycloudflare.com
```
Start the server:
```bash
.venv/bin/querybridge-http
```
Verify locally:
```bash
curl http://127.0.0.1:8765/health
# {"status":"ok","service":"querybridge"}
```

## 3. Expose ONLY port `8765` over HTTPS ($0 — no paid cloud needed)

### Option A — Cloudflare Quick Tunnel (fastest for demos)
```bash
brew install cloudflared
cloudflared tunnel --url http://127.0.0.1:8765
```
Copy the printed `https://<random>.trycloudflare.com` URL and append `/mcp`:
`https://<random>.trycloudflare.com/mcp`

### Option B — Tailscale Funnel (stable private/public URL)
```bash
brew install tailscale
tailscale funnel 8765
```
Use `https://<your-node>.<tailnet>.ts.net/mcp` (and add `*.ts.net` to `QUERYBRIDGE_ALLOWED_HOSTS`).

> **Security:** Never expose port `5432` (PostgreSQL). Never remove Bearer token auth from `querybridge-http`.

## 4. Install the thin `.mcpb` in Claude Desktop (Pilot Users & You)
1. Double-click [querybridge-client-0.1.0.mcpb](../dist/querybridge-client-0.1.0.mcpb) (or drag into **Claude Desktop → Settings → Extensions**).
2. Enter **only 2 fields** (no PostgreSQL details at all!):
   - **QueryBridge Endpoint URL:** `http://127.0.0.1:8765/mcp` (local test) or `https://<tunnel>/mcp` (remote pilot)
   - **Access Token:** the `qbt_...` token generated in Step 1 (stored encrypted in OS Keychain)
3. Click **Save** and start asking questions!

*(Also note: Claude Desktop must stay pointed to a single QueryBridge instance — remove the old direct DB `querybridge` extension or `claude_desktop_config.json` entry if you switch to `querybridge-client`.)*

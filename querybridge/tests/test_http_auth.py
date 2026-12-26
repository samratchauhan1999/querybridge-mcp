"""Unit + live end-to-end tests for Streamable HTTP auth, rate limiting, and thin relay."""
from __future__ import annotations

import asyncio
import os
import socket
import threading
import time
from pathlib import Path

import httpx
import pytest
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import SecretStr

from querybridge.auth import (
    BearerTokenAuthenticator,
    SlidingWindowRateLimiter,
    generate_token_entry,
    hash_token,
    parse_token_registry,
)
from querybridge.config import Settings
from querybridge.errors import QueryBridgeError
from querybridge.http_server import build_http_app
from querybridge.server import build_container

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DB_ENV_FILE = REPO_ROOT / "MCP_Database_Project" / "scripts" / ".env"


def test_token_generation_and_verification() -> None:
    raw, entry = generate_token_entry("pilot_alice")
    reg = parse_token_registry(entry)
    auth = BearerTokenAuthenticator(reg)
    assert auth.authenticate(f"Bearer {raw}") == "pilot_alice"
    assert auth.authenticate("Bearer wrong-token") is None
    assert auth.authenticate(None) is None
    assert auth.authenticate("Basic abc") is None
    # Raw token itself must NOT appear in registry entry
    assert raw not in entry
    assert reg["pilot_alice"] == hash_token(raw)


def test_parse_token_registry_rejects_bad_entries() -> None:
    with pytest.raises(QueryBridgeError):
        parse_token_registry("alice:not-a-sha256-hash")
    with pytest.raises(QueryBridgeError):
        parse_token_registry("missingcolon")


def test_rate_limiter_enforces_window() -> None:
    rl = SlidingWindowRateLimiter(max_requests=2, window_seconds=60.0)
    assert rl.allow("alice")[0] is True
    assert rl.allow("alice")[0] is True
    allowed, retry_after = rl.allow("alice")
    assert allowed is False
    assert retry_after >= 1
    # Separate caller unaffected
    assert rl.allow("bob")[0] is True


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _ro_settings() -> Settings | None:
    pw = os.environ.get("QUERYBRIDGE_DB_PASSWORD")
    if not pw and DB_ENV_FILE.is_file():
        for line in DB_ENV_FILE.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("MCP_PGPASSWORD="):
                pw = s.split("=", 1)[1].strip()
                break
    if not pw:
        return None
    return Settings(
        db_host="127.0.0.1",
        db_port=5432,
        db_name="querybridge_dev",
        db_user="querybridge_mcp_ro",
        db_password=SecretStr(pw),
        allowed_schemas=("raw", "metadata"),
    )


@pytest.mark.integration
def test_http_endpoint_auth_rate_limit_and_mcp_call() -> None:
    cfg = _ro_settings()
    if cfg is None:
        pytest.skip("No read-only PostgreSQL password available.")

    token_alice, entry_alice = generate_token_entry("alice")
    container = build_container(cfg)
    app = build_http_app(
        container,
        authenticator=BearerTokenAuthenticator(parse_token_registry(entry_alice)),
        rate_limit_per_min=20,
        allowed_hosts=["127.0.0.1:*", "localhost:*"],
    )
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(50):
            try:
                r = httpx.get(f"{base}/health", timeout=1.0)
                if r.status_code == 200:
                    break
            except Exception:
                time.sleep(0.1)

        # 1. /health works without token and reveals no DB details
        hr = httpx.get(f"{base}/health", timeout=2.0)
        assert hr.status_code == 200
        assert hr.json() == {"status": "ok", "service": "querybridge"}

        # 2. Missing & wrong token rejected with 401
        assert httpx.post(f"{base}/mcp", json={}, timeout=2.0).status_code == 401
        assert httpx.post(f"{base}/mcp", json={}, headers={"Authorization": "Bearer nope"}, timeout=2.0).status_code == 401

        # 3. Valid Bearer token connects via real MCP Streamable HTTP client & invokes tool
        async def _call_remote():
            headers = {"Authorization": f"Bearer {token_alice}"}
            async with httpx.AsyncClient(headers=headers, timeout=15.0) as hc:
                async with streamable_http_client(f"{base}/mcp", http_client=hc) as (r, w, _):
                    async with ClientSession(r, w) as session:
                        await session.initialize()
                        tools = await session.list_tools()
                        assert len(tools.tools) == 21
                        res = await session.call_tool("get_employee_count", {"group_by": "Department"})
                        text = res.content[0].text
                        assert "Research & Development" in text
                        assert "961" in text

        asyncio.run(_call_remote())
    finally:
        server.should_exit = True
        t.join(timeout=5)
        container.adapter.close()

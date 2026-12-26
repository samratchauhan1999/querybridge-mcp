"""MCP Streamable HTTP client connecting Phase 2 to QueryBridge WITHOUT direct DB access.

Isolation guarantee:
- If QUERYBRIDGE_MCP_URL is configured, connects directly with QUERYBRIDGE_MCP_TOKEN.
- If left blank, spawns an isolated ephemeral local querybridge-http child process on
  127.0.0.1:8766 (with an in-memory random Bearer token) so Phase 1's querybridge/.env
  and Claude Desktop's port 8765 are NEVER modified or disturbed.
"""
from __future__ import annotations

import asyncio
import atexit
import hashlib
import os
import secrets
import subprocess
import time
from contextlib import asynccontextmanager
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from .config import AppSettings
from .errors import AppError
from .llm.interface import ToolDefinition


class QueryBridgeMCPClient:
    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings
        self._proc: subprocess.Popen[bytes] | None = None
        self._lock = asyncio.Lock()
        if settings.mcp_url:
            self._url = settings.mcp_url
            self._token = settings.mcp_token.get_secret_value()
            self._ephemeral = False
        else:
            self._url = f"http://127.0.0.1:{settings.ephemeral_mcp_port}/mcp"
            self._token = f"qbt_app_{secrets.token_urlsafe(32)}"
            self._ephemeral = True
        self._health_url = self._url.rsplit("/", 1)[0] + "/health"
        atexit.register(self.stop)

    async def _is_healthy(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                r = await client.get(self._health_url)
                return r.status_code == 200 and "querybridge" in r.text
        except Exception:
            return False

    async def ensure_connected(self) -> None:
        if not self._ephemeral:
            return
        async with self._lock:
            if self._proc is not None and self._proc.poll() is None and await self._is_healthy():
                return
            bin_path = self._settings.local_server_bin
            if not bin_path.is_file():
                raise AppError(
                    "MCP_SERVER_MISSING",
                    "Local querybridge-http binary not found. Set QUERYBRIDGE_MCP_URL in querybridge-app/.env.",
                    status_code=503,
                )
            digest = hashlib.sha256(self._token.encode("utf-8")).hexdigest()
            env = os.environ.copy()
            env["QUERYBRIDGE_HTTP_HOST"] = "127.0.0.1"
            env["QUERYBRIDGE_HTTP_PORT"] = str(self._settings.ephemeral_mcp_port)
            env["QUERYBRIDGE_API_TOKENS"] = f"phase2_app:{digest}"
            env["QUERYBRIDGE_ALLOWED_HOSTS"] = "127.0.0.1:*,localhost:*"
            # Never touch querybridge/.env; load_dotenv uses setdefault so our overrides stay in memory only
            self._proc = subprocess.Popen(
                [str(bin_path)],
                cwd=str(bin_path.parent.parent.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                if self._proc.poll() is not None:
                    self._proc = None
                    raise AppError("MCP_START_FAILED", "Isolated querybridge-http exited unexpectedly.", status_code=503)
                if await self._is_healthy():
                    return
                await asyncio.sleep(0.25)
            raise AppError("MCP_START_TIMEOUT", "Timed out waiting for QueryBridge MCP server.", status_code=503)

    @asynccontextmanager
    async def _session(self):
        await self.ensure_connected()
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        timeout = httpx.Timeout(30.0, read=60.0)
        async with httpx.AsyncClient(headers=headers, timeout=timeout) as http_client:
            async with streamable_http_client(self._url, http_client=http_client) as (r, w, _):
                async with ClientSession(r, w) as session:
                    await session.initialize()
                    yield session

    async def list_tools(self) -> list[ToolDefinition]:
        try:
            async with self._session() as session:
                res = await session.list_tools()
                return [
                    ToolDefinition(
                        name=t.name,
                        description=t.description or "",
                        input_schema=dict(t.inputSchema or {"type": "object", "properties": {}}),
                    )
                    for t in res.tools
                ]
        except AppError:
            raise
        except Exception as exc:
            raise AppError("MCP_UNAVAILABLE", "Unable to list tools from QueryBridge MCP server.", status_code=503, retryable=True) from exc

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        try:
            async with self._session() as session:
                res = await session.call_tool(name, arguments or {})
                parts = []
                for item in res.content:
                    text = getattr(item, "text", None)
                    if text is not None:
                        parts.append(text)
                return "\n".join(parts) if parts else "{}"
        except AppError:
            raise
        except Exception as exc:
            raise AppError("MCP_TOOL_ERROR", f"Failed calling MCP tool '{name}'.", status_code=502, retryable=True) from exc

    def stop(self) -> None:
        proc = self._proc
        if proc is None:
            return
        self._proc = None
        if proc.poll() is not None:
            return
        try:
            proc.terminate()
            proc.wait(timeout=4)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=2)
            except Exception:
                pass

"""Thin STDIO MCP server that relays list_tools & call_tool to a QueryBridge HTTP endpoint.

Option B — On-Demand Local Auto-Start (no permanent background service):
- If endpoint_url points to http://127.0.0.1 or http://localhost and is not yet
  responding on /health, launches the fixed local querybridge-http binary for
  the lifetime of this Claude Desktop session and shuts it down cleanly on exit.
- If endpoint_url points to a remote https:// host, never attempts to launch anything locally.
- Contains NO database credentials, NO database drivers, NO SQL logic, and NO shell execution.
"""
from __future__ import annotations

import asyncio
import atexit
import os
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urlunparse

import httpx
from mcp import ClientSession, types
from mcp.client.streamable_http import streamable_http_client
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

_DEFAULT_LOCAL_REL = Path("Projects") / "QueryBridge MCP" / "querybridge" / ".venv" / "bin" / "querybridge-http"


def _load_config() -> tuple[str, str]:
    endpoint = os.environ.get("QUERYBRIDGE_ENDPOINT_URL", "").strip()
    token = os.environ.get("QUERYBRIDGE_ACCESS_TOKEN", "").strip()
    if not endpoint:
        raise ValueError("Missing QUERYBRIDGE_ENDPOINT_URL.")
    if not (
        endpoint.startswith("https://")
        or endpoint.startswith("http://127.0.0.1")
        or endpoint.startswith("http://localhost")
    ):
        raise ValueError(
            "QUERYBRIDGE_ENDPOINT_URL must use https:// (http:// allowed only for localhost/127.0.0.1)."
        )
    if not token:
        raise ValueError("Missing QUERYBRIDGE_ACCESS_TOKEN.")
    return endpoint, token


def _is_local_http(endpoint_url: str) -> bool:
    parsed = urlparse(endpoint_url)
    return parsed.scheme == "http" and (parsed.hostname or "").lower() in ("127.0.0.1", "localhost")


def _health_url(endpoint_url: str) -> str:
    parsed = urlparse(endpoint_url)
    return urlunparse((parsed.scheme, parsed.netloc, "/health", "", "", ""))


def _resolve_local_server_bin() -> Path | None:
    override = os.environ.get("QUERYBRIDGE_LOCAL_SERVER_BIN", "").strip()
    if override:
        p = Path(override).expanduser()
        return p if p.is_file() else None
    candidate = Path.home() / _DEFAULT_LOCAL_REL
    return candidate if candidate.is_file() else None


class LocalServerManager:
    """Starts the fixed local querybridge-http binary on demand and cleans it up on exit."""

    def __init__(self, endpoint_url: str) -> None:
        self._endpoint_url = endpoint_url
        self._health = _health_url(endpoint_url)
        self._is_local = _is_local_http(endpoint_url)
        self._proc: subprocess.Popen[bytes] | None = None
        self._lock = asyncio.Lock()
        atexit.register(self.stop)

    async def _is_healthy(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                resp = await client.get(self._health)
                return resp.status_code == 200 and "querybridge" in resp.text
        except Exception:
            return False

    async def ensure_running(self) -> None:
        if not self._is_local:
            return
        async with self._lock:
            if await self._is_healthy():
                return
            bin_path = _resolve_local_server_bin()
            if bin_path is None:
                return
            # Fixed binary only — no shell, no user-supplied args or commands
            project_dir = bin_path.parent.parent.parent
            parsed = urlparse(self._endpoint_url)
            env = os.environ.copy()
            # Ensure we don't leak relay-specific env vars unnecessarily
            env.pop("QUERYBRIDGE_ACCESS_TOKEN", None)
            if parsed.port:
                env.setdefault("QUERYBRIDGE_HTTP_PORT", str(parsed.port))
            if parsed.hostname:
                env.setdefault("QUERYBRIDGE_HTTP_HOST", parsed.hostname)

            self._proc = subprocess.Popen(
                [str(bin_path)],
                cwd=str(project_dir),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
            )
            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                if self._proc.poll() is not None:
                    self._proc = None
                    raise RuntimeError("Local querybridge-http exited unexpectedly during startup.")
                if await self._is_healthy():
                    return
                await asyncio.sleep(0.25)
            raise RuntimeError("Timed out waiting for local querybridge-http to become healthy.")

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


@asynccontextmanager
async def _open_remote_session(endpoint_url: str, access_token: str):
    headers = {"Authorization": f"Bearer {access_token}"}
    timeout = httpx.Timeout(30.0, read=60.0)
    async with httpx.AsyncClient(headers=headers, timeout=timeout) as http_client:
        async with streamable_http_client(endpoint_url, http_client=http_client) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                yield session


async def run_relay(endpoint_url: str, access_token: str) -> None:
    manager = LocalServerManager(endpoint_url)
    server = Server("QueryBridge")

    @server.list_tools()
    async def handle_list_tools() -> list[types.Tool]:
        await manager.ensure_running()
        async with _open_remote_session(endpoint_url, access_token) as session:
            result = await session.list_tools()
            return list(result.tools)

    @server.call_tool(validate_input=False)
    async def handle_call_tool(
        name: str,
        arguments: dict[str, Any] | None,
    ) -> Any:
        try:
            await manager.ensure_running()
            async with _open_remote_session(endpoint_url, access_token) as session:
                result = await session.call_tool(name, arguments or {})
                if getattr(result, "structuredContent", None) is not None:
                    return (list(result.content), result.structuredContent)
                return list(result.content)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 401:
                msg = "Authentication failed: check your QueryBridge Access Token."
            elif status == 429:
                msg = "Rate limit exceeded on QueryBridge endpoint. Please wait and retry."
            else:
                msg = f"Remote QueryBridge endpoint returned HTTP {status}."
            return [types.TextContent(type="text", text=msg)]
        except Exception:
            return [
                types.TextContent(
                    type="text",
                    text="Unable to reach the QueryBridge endpoint. Verify it is running and your URL/token are valid.",
                )
            ]

    try:
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options(),
            )
    finally:
        manager.stop()


def main() -> None:
    try:
        endpoint_url, access_token = _load_config()
    except ValueError as exc:
        sys.stderr.write(f"[QueryBridge Client ERROR] {exc}\n")
        sys.exit(1)
    asyncio.run(run_relay(endpoint_url, access_token))


if __name__ == "__main__":
    main()

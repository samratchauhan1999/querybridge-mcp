"""End-to-end Phase 2 tests: FastAPI -> MCP Client -> isolated querybridge-http -> PostgreSQL 19."""
from __future__ import annotations

import socket
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from querybridge_app.api import create_app
from querybridge_app.config import load_app_settings
from querybridge_app.llm.interface import LLMProvider, LLMResponse, ToolCall
from querybridge_app.mcp_client import QueryBridgeMCPClient
from querybridge_app.sessions import SessionStore


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class ScriptedToolLLM(LLMProvider):
    """Drives a real MCP tool call against live PostgreSQL without relying on external LLM quotas."""

    def __init__(self) -> None:
        self._step = 0

    @property
    def provider_name(self) -> str:
        return "scripted-e2e"

    @property
    def model_name(self) -> str:
        return "test"

    async def generate(self, messages, tools) -> LLMResponse:
        if self._step == 0:
            self._step += 1
            return LLMResponse(
                content=None,
                tool_calls=[ToolCall(id="call_1", name="get_employee_count", arguments={"group_by": "Department"})],
            )
        tool_msg = messages[-1]["content"]
        return LLMResponse(content=f"Verified live MCP result: {tool_msg}", tool_calls=[])


@pytest.mark.integration
def test_app_to_mcp_to_postgres_e2e(tmp_path: Path) -> None:
    cfg = load_app_settings()
    cfg = cfg.model_copy(update={
        "mcp_url": "",
        "ephemeral_mcp_port": _free_port(),
        "sessions_db_path": tmp_path / "e2e_sessions.db",
    })
    mcp_client = QueryBridgeMCPClient(cfg)
    app = create_app(
        cfg,
        llm=ScriptedToolLLM(),
        mcp_client=mcp_client,
        sessions=SessionStore(cfg.sessions_db_path),
    )
    try:
        with TestClient(app) as tc:
            tools_r = tc.get("/api/tools")
            assert tools_r.status_code == 200
            assert tools_r.json()["count"] == 21

            chat_r = tc.post("/api/chat", json={"message": "Employee count by department?"})
            assert chat_r.status_code == 200, chat_r.text
            body = chat_r.json()
            assert "Research & Development" in body["answer"]
            assert "961" in body["answer"]
            assert "446" in body["answer"]
            assert "63" in body["answer"]
            assert body["tool_trace"][0]["tool"] == "get_employee_count"
            assert body["tool_trace"][0]["status"] == "ok"

            # Persisted in SQLite session store
            sess_r = tc.get(f"/api/sessions/{body['session_id']}")
            assert sess_r.status_code == 200
            assert len(sess_r.json()["messages"]) == 2
    finally:
        mcp_client.stop()

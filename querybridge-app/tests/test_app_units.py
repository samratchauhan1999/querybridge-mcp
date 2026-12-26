"""Unit tests for Phase 2 sessions, LLM adapter normalization, orchestrator bounds, and API."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from querybridge_app.api import create_app
from querybridge_app.config import AppSettings
from querybridge_app.errors import AppError
from querybridge_app.llm.interface import LLMProvider, LLMResponse, ToolCall, ToolDefinition
from querybridge_app.llm.openai_compat import OpenAICompatibleAdapter
from querybridge_app.orchestrator import ChatOrchestrator
from querybridge_app.sessions import SessionStore


class FakeMCPClient:
    def __init__(self, tools: list[ToolDefinition], result: str = '{"ok": true}') -> None:
        self._tools = tools
        self._result = result
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def list_tools(self) -> list[ToolDefinition]:
        return self._tools

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        self.calls.append((name, arguments))
        return self._result

    def stop(self) -> None:
        pass


class LoopingLLM(LLMProvider):
    def __init__(self, responses: list[LLMResponse]) -> None:
        self._responses = list(responses)
        self._idx = 0

    @property
    def provider_name(self) -> str:
        return "fake"

    @property
    def model_name(self) -> str:
        return "fake-1"

    async def generate(self, messages, tools) -> LLMResponse:
        r = self._responses[min(self._idx, len(self._responses) - 1)]
        self._idx += 1
        return r


def test_session_store_crud_and_isolation(tmp_path: Path) -> None:
    store = SessionStore(tmp_path / "sessions.db")
    s1 = store.create_session(owner_id="alice")
    store.append_message(s1["session_id"], "user", "Top categories?", owner_id="alice")
    store.append_message(
        s1["session_id"], "assistant", "Done.", owner_id="alice", tool_trace=[{"tool": "get_top_product_categories"}]
    )

    loaded = store.get_session(s1["session_id"], owner_id="alice")
    assert loaded["title"] == "Top categories?"
    assert len(loaded["messages"]) == 2
    assert loaded["messages"][1]["tool_trace"][0]["tool"] == "get_top_product_categories"

    # Cross-owner isolation
    with pytest.raises(AppError) as exc:
        store.get_session(s1["session_id"], owner_id="bob")
    assert exc.value.status_code == 404
    assert store.list_sessions(owner_id="bob") == []


def test_orchestrator_rejects_unregistered_tool_and_caps_rounds(tmp_path: Path) -> None:
    cfg = AppSettings(
        llm_provider="groq",
        llm_api_key=SecretStr("secret-never-shown"),
        llm_base_url="https://api.groq.com/openai/v1",
        llm_model="m",
        max_tool_rounds=2,
        sessions_db_path=tmp_path / "s.db",
    )
    tool = ToolDefinition(name="get_employee_count", description="Count employees", input_schema={"type": "object"})
    mcp = FakeMCPClient([tool])
    llm = LoopingLLM([
        LLMResponse(content=None, tool_calls=[ToolCall(id="1", name="drop_database_evil", arguments={})]),
        LLMResponse(content=None, tool_calls=[ToolCall(id="2", name="get_employee_count", arguments={"group_by": "Department"})]),
    ])
    orch = ChatOrchestrator(llm, mcp, cfg)
    out = asyncio.run(orch.run_turn([], "Count employees", session_id="sid"))
    assert "maximum tool-call budget" in out["answer"]
    assert out["tool_trace"][0]["status"] == "rejected"
    assert out["tool_trace"][1]["status"] == "ok"
    assert len(mcp.calls) == 1  # rejected tool never reached MCP server


def test_openai_compat_adapter_serialization() -> None:
    tools = [ToolDefinition(name="t", description="desc", input_schema={"type": "object", "properties": {}})]
    ser = OpenAICompatibleAdapter._serialize_tools(tools)
    assert ser[0]["type"] == "function"
    assert ser[0]["function"]["name"] == "t"

    parsed = OpenAICompatibleAdapter._parse_tool_calls([
        {"id": "c1", "function": {"name": "t", "arguments": '{"limit": 5}'}},
        {"id": "c2", "function": {"name": "t", "arguments": "not-json"}},
    ])
    assert parsed[0].arguments == {"limit": 5}
    assert parsed[1].arguments == {}


def test_api_health_sessions_and_chat_without_leaking_keys(tmp_path: Path) -> None:
    cfg = AppSettings(
        llm_provider="groq",
        llm_api_key=SecretStr("super-secret-llm-key-12345"),
        llm_base_url="https://api.groq.com/openai/v1",
        llm_model="openai/gpt-oss-120b",
        sessions_db_path=tmp_path / "s.db",
    )
    tool = ToolDefinition(name="get_employee_count", description="Count", input_schema={"type": "object"})
    mcp = FakeMCPClient([tool], result='{"rows":[["Sales",446]]}')
    llm = LoopingLLM([
        LLMResponse(content=None, tool_calls=[ToolCall(id="1", name="get_employee_count", arguments={})]),
        LLMResponse(content="Sales has 446 employees.", tool_calls=[]),
    ])
    app = create_app(cfg, llm=llm, mcp_client=mcp, sessions=SessionStore(cfg.sessions_db_path))
    tc = TestClient(app)

    hr = tc.get("/api/health")
    assert hr.status_code == 200
    assert "super-secret-llm-key-12345" not in hr.text

    cr = tc.post("/api/chat", json={"message": "How many employees in Sales?"})
    assert cr.status_code == 200
    body = cr.json()
    assert body["answer"] == "Sales has 446 employees."
    assert len(body["tool_trace"]) == 1
    assert "super-secret-llm-key-12345" not in cr.text
    assert tc.get("/").status_code == 200

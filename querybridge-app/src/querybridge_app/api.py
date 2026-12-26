"""FastAPI backend for QueryBridge Phase 2 standalone chatbot (§13.1).

Strictly local single-user prototype by default (127.0.0.1:8080).
Never connects directly to PostgreSQL; invokes tools strictly via QueryBridgeMCPClient.
Never exposes LLM API keys or MCP tokens to the frontend.
"""
from __future__ import annotations

import atexit
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import APP_ROOT, AppSettings, load_app_settings
from .errors import AppError
from .llm.openai_compat import OpenAICompatibleAdapter
from .mcp_client import QueryBridgeMCPClient
from .orchestrator import ChatOrchestrator
from .sessions import SessionStore

STATIC_DIR = APP_ROOT / "static"


class CreateSessionRequest(BaseModel):
    title: str = Field(default="New conversation", max_length=120)


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str = Field(..., min_length=1, max_length=20000)


def create_app(
    settings: AppSettings | None = None,
    *,
    llm=None,
    mcp_client: QueryBridgeMCPClient | None = None,
    sessions: SessionStore | None = None,
) -> FastAPI:
    cfg = settings or load_app_settings()
    llm_adapter = llm or OpenAICompatibleAdapter(cfg)
    client = mcp_client or QueryBridgeMCPClient(cfg)
    store = sessions or SessionStore(cfg.sessions_db_path)
    orchestrator = ChatOrchestrator(llm_adapter, client, cfg)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        client.stop()

    app = FastAPI(title="QueryBridge Chat", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(AppError)
    async def _app_error_handler(_req: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"status": "error", "error": {"code": exc.code, "message": exc.message, "retryable": exc.retryable}},
        )

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "mode": "local_single_user_prototype",
            "provider": llm_adapter.provider_name,
            "model": llm_adapter.model_name,
            "mcp_mode": "remote" if cfg.mcp_url else "isolated_ephemeral_local",
        }

    @app.get("/api/tools")
    async def list_tools() -> dict[str, Any]:
        tools = await client.list_tools()
        return {
            "count": len(tools),
            "tools": [{"name": t.name, "description": t.description} for t in tools],
        }

    @app.get("/api/sessions")
    async def list_sessions() -> dict[str, Any]:
        return {"sessions": store.list_sessions(owner_id="local")}

    @app.post("/api/sessions")
    async def create_session(req: CreateSessionRequest) -> dict[str, Any]:
        return store.create_session(owner_id="local", title=req.title)

    @app.get("/api/sessions/{session_id}")
    async def get_session(session_id: str) -> dict[str, Any]:
        return store.get_session(session_id, owner_id="local")

    @app.delete("/api/sessions/{session_id}")
    async def delete_session(session_id: str) -> dict[str, Any]:
        store.delete_session(session_id, owner_id="local")
        return {"deleted": True, "session_id": session_id}

    @app.post("/api/chat")
    async def chat(req: ChatRequest) -> dict[str, Any]:
        msg = req.message.strip()
        if not msg:
            raise AppError("INVALID_INPUT", "Message must not be empty.", status_code=400)
        if len(msg) > cfg.max_message_chars:
            raise AppError(
                "INPUT_TOO_LARGE",
                f"Message exceeds maximum length ({cfg.max_message_chars} characters).",
                status_code=400,
            )

        session_id = req.session_id
        if session_id:
            session_data = store.get_session(session_id, owner_id="local")
            history = [{"role": m["role"], "content": m["content"]} for m in session_data["messages"]]
        else:
            created = store.create_session(owner_id="local", title="New conversation")
            session_id = created["session_id"]
            history = []

        # Persist user message first; run orchestrator; persist assistant message
        store.append_message(session_id, "user", msg, owner_id="local")
        turn = await orchestrator.run_turn(history, msg, session_id=session_id)
        store.append_message(
            session_id,
            "assistant",
            turn["answer"],
            owner_id="local",
            tool_trace=turn["tool_trace"],
        )
        return {
            "session_id": session_id,
            **turn,
        }

    if STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

        @app.get("/")
        async def index() -> FileResponse:
            return FileResponse(str(STATIC_DIR / "index.html"))

    return app


def main() -> None:
    cfg = load_app_settings()
    client = QueryBridgeMCPClient(cfg)
    atexit.register(client.stop)
    app = create_app(cfg, mcp_client=client)
    print(f"QueryBridge Chat starting at http://{cfg.app_host}:{cfg.app_port} ({cfg.llm_provider} / {cfg.llm_model})")
    uvicorn.run(app, host=cfg.app_host, port=cfg.app_port, log_level="warning")


if __name__ == "__main__":
    main()

"""Externalized Phase 2 configuration. Secrets stay in SecretStr and are never logged."""
from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field, SecretStr

from .errors import AppError

APP_ROOT = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = APP_ROOT.parent


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


class AppSettings(BaseModel):
    llm_provider: str = "groq"  # groq | grok | custom
    llm_api_key: SecretStr
    llm_base_url: str
    llm_model: str

    mcp_url: str = ""
    mcp_token: SecretStr = SecretStr("")
    local_server_bin: Path = Field(
        default=REPO_ROOT / "querybridge" / ".venv" / "bin" / "querybridge-http"
    )
    ephemeral_mcp_port: int = Field(default=8766, ge=1024, le=65535)

    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8080, ge=1024, le=65535)
    max_tool_rounds: int = Field(default=8, ge=1, le=20)
    request_timeout_seconds: int = Field(default=60, ge=5, le=180)
    max_message_chars: int = Field(default=4000, ge=50, le=20000)
    max_history_messages: int = Field(default=24, ge=4, le=100)
    sessions_db_path: Path = Field(default=APP_ROOT / "data" / "sessions.db")
    log_level: str = "INFO"

    def safe_summary(self) -> dict[str, object]:
        return {
            "llm_provider": self.llm_provider,
            "llm_base_url": self.llm_base_url,
            "llm_model": self.llm_model,
            "mcp_mode": "remote" if self.mcp_url else "isolated_ephemeral_local",
            "max_tool_rounds": self.max_tool_rounds,
            "sessions_db_path": str(self.sessions_db_path),
            "app_host": self.app_host,
            "app_port": self.app_port,
        }


def load_app_settings(env_file: Path | None = None) -> AppSettings:
    _load_dotenv(env_file or (APP_ROOT / ".env"))

    provider = os.environ.get("LLM_PROVIDER", "groq").strip().lower()
    if provider == "grok":
        key = os.environ.get("XAI_API_KEY", "").strip()
        base_url = os.environ.get("XAI_BASE_URL", "https://api.x.ai/v1").strip().rstrip("/")
        model = os.environ.get("XAI_MODEL", "grok-3-mini").strip()
        key_name = "XAI_API_KEY"
    elif provider == "groq":
        key = os.environ.get("GROQ_API_KEY", "").strip() or os.environ.get("XAI_API_KEY", "").strip()
        base_url = os.environ.get("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip().rstrip("/")
        model = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b").strip()
        key_name = "GROQ_API_KEY"
    else:
        key = os.environ.get("LLM_API_KEY", "").strip()
        base_url = os.environ.get("LLM_BASE_URL", "").strip().rstrip("/")
        model = os.environ.get("LLM_MODEL", "").strip()
        key_name = "LLM_API_KEY"

    if not key:
        raise AppError("CONFIGURATION_ERROR", f"Missing required API key ({key_name}).", status_code=500)
    if not base_url or not model:
        raise AppError("CONFIGURATION_ERROR", "LLM base URL and model name must be configured.", status_code=500)

    raw_db = os.environ.get("SESSIONS_DB_PATH", "data/sessions.db")
    db_path = Path(raw_db)
    if not db_path.is_absolute():
        db_path = APP_ROOT / db_path

    return AppSettings(
        llm_provider=provider,
        llm_api_key=SecretStr(key),
        llm_base_url=base_url,
        llm_model=model,
        mcp_url=os.environ.get("QUERYBRIDGE_MCP_URL", "").strip(),
        mcp_token=SecretStr(os.environ.get("QUERYBRIDGE_MCP_TOKEN", "").strip()),
        ephemeral_mcp_port=int(os.environ.get("QUERYBRIDGE_EPHEMERAL_MCP_PORT", "8766")),
        app_host=os.environ.get("APP_HOST", "127.0.0.1"),
        app_port=int(os.environ.get("APP_PORT", "8080")),
        max_tool_rounds=int(os.environ.get("MAX_TOOL_ROUNDS", "8")),
        request_timeout_seconds=int(os.environ.get("REQUEST_TIMEOUT_SECONDS", "60")),
        max_message_chars=int(os.environ.get("MAX_MESSAGE_CHARS", "4000")),
        sessions_db_path=db_path,
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    )

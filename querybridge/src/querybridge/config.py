"""Externalized, validated configuration for QueryBridge Phase 1.

Secrets are stored in SecretStr so they are never accidentally serialized into repr/logs.
"""
from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field, SecretStr, field_validator

from .errors import ErrorCode, QueryBridgeError

PACKAGE_ROOT = Path(__file__).resolve().parent.parent.parent


def _load_dotenv_file(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


class Settings(BaseModel):
    db_host: str = "127.0.0.1"
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = "querybridge_dev"
    db_user: str = "querybridge_mcp_ro"
    db_password: SecretStr

    allowed_schemas: tuple[str, ...] = ("raw", "metadata")

    query_timeout_seconds: int = Field(default=15, ge=1, le=300)
    max_rows: int = Field(default=5000, ge=1, le=50000)
    max_result_bytes: int = Field(default=2 * 1024 * 1024, ge=4096, le=20 * 1024 * 1024)
    db_pool_min: int = Field(default=1, ge=1, le=10)
    db_pool_max: int = Field(default=4, ge=1, le=20)
    connect_timeout_seconds: int = Field(default=5, ge=1, le=30)

    catalog_path: Path = Field(default=PACKAGE_ROOT / "catalog" / "catalog.yaml")
    log_level: str = "INFO"

    @field_validator("allowed_schemas", mode="before")
    @classmethod
    def _parse_schemas(cls, value: object) -> tuple[str, ...]:
        if isinstance(value, str):
            parts = [p.strip().lower() for p in value.split(",") if p.strip()]
        elif isinstance(value, (list, tuple, set)):
            parts = [str(p).strip().lower() for p in value if str(p).strip()]
        else:
            raise ValueError("allowed_schemas must be a comma-separated string or sequence.")
        if not parts:
            raise ValueError("allowed_schemas must contain at least one schema.")
        forbidden = {"pg_catalog", "information_schema", "pg_toast"}
        bad = sorted(set(parts) & forbidden)
        if bad:
            raise ValueError(f"System schemas cannot be allowlisted directly: {bad}")
        return tuple(dict.fromkeys(parts))

    @field_validator("db_pool_max")
    @classmethod
    def _check_pool_bounds(cls, v: int, info) -> int:
        min_v = info.data.get("db_pool_min", 1)
        if v < min_v:
            raise ValueError("db_pool_max must be >= db_pool_min.")
        return v

    def safe_summary(self) -> dict[str, object]:
        """Return non-secret configuration summary suitable for startup diagnostics."""
        return {
            "db_host": self.db_host,
            "db_port": self.db_port,
            "db_name": self.db_name,
            "db_user": self.db_user,
            "allowed_schemas": list(self.allowed_schemas),
            "query_timeout_seconds": self.query_timeout_seconds,
            "max_rows": self.max_rows,
            "max_result_bytes": self.max_result_bytes,
            "catalog_path": str(self.catalog_path),
        }


def load_settings(env_file: Path | None = None) -> Settings:
    """Load and validate Settings from environment variables (and optional .env file)."""
    _load_dotenv_file(env_file or (PACKAGE_ROOT / ".env"))

    pw = os.environ.get("QUERYBRIDGE_DB_PASSWORD", "")
    if not pw:
        raise QueryBridgeError(
            ErrorCode.CONFIGURATION_ERROR,
            "Missing required database password environment variable (QUERYBRIDGE_DB_PASSWORD).",
            retryable=False,
        )

    raw_catalog = os.environ.get("QUERYBRIDGE_CATALOG_PATH", "catalog/catalog.yaml")
    cat_path = Path(raw_catalog)
    if not cat_path.is_absolute():
        cat_path = PACKAGE_ROOT / cat_path

    try:
        return Settings(
            db_host=os.environ.get("QUERYBRIDGE_DB_HOST", "127.0.0.1"),
            db_port=int(os.environ.get("QUERYBRIDGE_DB_PORT", "5432")),
            db_name=os.environ.get("QUERYBRIDGE_DB_NAME", "querybridge_dev"),
            db_user=os.environ.get("QUERYBRIDGE_DB_USER", "querybridge_mcp_ro"),
            db_password=SecretStr(pw),
            allowed_schemas=os.environ.get("QUERYBRIDGE_ALLOWED_SCHEMAS", "raw,metadata"),
            query_timeout_seconds=int(os.environ.get("QUERYBRIDGE_QUERY_TIMEOUT_SECONDS", "15")),
            max_rows=int(os.environ.get("QUERYBRIDGE_MAX_ROWS", "5000")),
            max_result_bytes=int(os.environ.get("QUERYBRIDGE_MAX_RESULT_BYTES", str(2 * 1024 * 1024))),
            db_pool_min=int(os.environ.get("QUERYBRIDGE_DB_POOL_MIN", "1")),
            db_pool_max=int(os.environ.get("QUERYBRIDGE_DB_POOL_MAX", "4")),
            connect_timeout_seconds=int(os.environ.get("QUERYBRIDGE_CONNECT_TIMEOUT_SECONDS", "5")),
            catalog_path=cat_path,
            log_level=os.environ.get("QUERYBRIDGE_LOG_LEVEL", "INFO").upper(),
        )
    except Exception as exc:
        raise QueryBridgeError(
            ErrorCode.CONFIGURATION_ERROR,
            f"Invalid QueryBridge configuration: {exc}",
            retryable=False,
        ) from exc

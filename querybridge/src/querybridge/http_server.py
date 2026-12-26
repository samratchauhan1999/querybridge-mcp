"""Remote Streamable HTTP entry point for QueryBridge MCP Server.

Architecture:
- Holds all PostgreSQL credentials strictly on the server (querybridge/.env).
- Binds to 127.0.0.1:8765 by default so only an HTTPS tunnel (Cloudflare Tunnel /
  Tailscale Funnel) exposes the endpoint externally; PostgreSQL 5432 stays private.
- Protects /mcp with hashed per-user Bearer token auth and per-caller rate limiting.
- Exposes a minimal unauthenticated /health endpoint with zero database details.
"""
from __future__ import annotations

import atexit
import os
import sys

import uvicorn
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from .auth import BearerTokenAuthenticator, SlidingWindowRateLimiter, parse_token_registry
from .config import Settings, load_settings
from .errors import QueryBridgeError
from .logging_audit import caller_id_var
from .server import AppContainer, build_container, create_server


class AuthAndRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        *,
        authenticator: BearerTokenAuthenticator,
        rate_limiter: SlidingWindowRateLimiter,
        audit,
    ) -> None:
        super().__init__(app)
        self._auth = authenticator
        self._limiter = rate_limiter
        self._audit = audit

    async def dispatch(self, request: Request, call_next):
        if request.url.path == "/health":
            return await call_next(request)

        caller = self._auth.authenticate(request.headers.get("authorization"))
        if caller is None:
            self._audit.emit(
                "http_auth_failed",
                outcome="rejected",
                error_code="UNAUTHORIZED",
                extra={"path": request.url.path},
            )
            return JSONResponse(
                {"status": "error", "error": {"code": "UNAUTHORIZED", "message": "Valid Bearer token required."}},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )

        allowed, retry_after = self._limiter.allow(caller)
        if not allowed:
            self._audit.emit(
                "http_rate_limited",
                outcome="rejected",
                error_code="RATE_LIMITED",
                extra={"caller": caller, "retry_after": retry_after},
            )
            return JSONResponse(
                {"status": "error", "error": {"code": "RATE_LIMITED", "message": "Rate limit exceeded."}},
                status_code=429,
                headers={"Retry-After": str(retry_after)},
            )

        token = caller_id_var.set(caller)
        try:
            return await call_next(request)
        finally:
            caller_id_var.reset(token)


def build_http_app(
    container: AppContainer,
    *,
    authenticator: BearerTokenAuthenticator,
    rate_limit_per_min: int = 60,
    allowed_hosts: list[str] | None = None,
) -> Starlette:
    hosts = allowed_hosts or ["127.0.0.1:*", "localhost:*"]
    enable_rebinding_protection = "*" not in hosts
    ts = TransportSecuritySettings(
        enable_dns_rebinding_protection=enable_rebinding_protection,
        allowed_hosts=hosts if enable_rebinding_protection else [],
    )
    mcp = create_server(
        container,
        stateless_http=True,
        json_response=True,
        transport_security=ts,
    )
    mcp_app = mcp.streamable_http_app()

    async def health(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok", "service": "querybridge"})

    app = Starlette(
        routes=[
            Route("/health", health, methods=["GET"]),
            Mount("/", app=mcp_app),
        ],
        lifespan=mcp_app.router.lifespan_context,
    )
    limiter = SlidingWindowRateLimiter(max_requests=rate_limit_per_min, window_seconds=60.0)
    app.add_middleware(
        AuthAndRateLimitMiddleware,
        authenticator=authenticator,
        rate_limiter=limiter,
        audit=container.audit,
    )
    return app


def _parse_allowed_hosts(raw: str) -> list[str]:
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    return parts or ["127.0.0.1:*", "localhost:*"]


def main() -> None:
    try:
        settings: Settings = load_settings()
        raw_tokens = os.environ.get("QUERYBRIDGE_API_TOKENS", "")
        registry = parse_token_registry(raw_tokens)
        authenticator = BearerTokenAuthenticator(registry)
        host = os.environ.get("QUERYBRIDGE_HTTP_HOST", "127.0.0.1")
        port = int(os.environ.get("QUERYBRIDGE_HTTP_PORT", "8765"))
        rate_limit = int(os.environ.get("QUERYBRIDGE_RATE_LIMIT_PER_MIN", "60"))
        allowed_hosts = _parse_allowed_hosts(
            os.environ.get("QUERYBRIDGE_ALLOWED_HOSTS", "127.0.0.1:*,localhost:*")
        )
        container = build_container(settings)
    except Exception as exc:
        msg = exc.message if isinstance(exc, QueryBridgeError) else "Failed to initialize QueryBridge HTTP server."
        sys.stderr.write(f"[QueryBridge HTTP STARTUP ERROR] {msg}\n")
        sys.exit(1)

    atexit.register(container.adapter.close)
    container.audit.emit(
        "http_server_starting",
        outcome="ok",
        extra={
            "host": host,
            "port": port,
            "registered_users": sorted(registry.keys()),
            "rate_limit_per_min": rate_limit,
            "allowed_hosts": allowed_hosts,
        },
    )
    app = build_http_app(
        container,
        authenticator=authenticator,
        rate_limit_per_min=rate_limit,
        allowed_hosts=allowed_hosts,
    )
    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()

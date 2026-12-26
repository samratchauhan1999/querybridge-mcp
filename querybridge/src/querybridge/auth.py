"""Per-user hashed Bearer token auth & sliding-window rate limiter for HTTP MCP mode.

Tokens are stored ONLY as SHA-256 hex digests in QUERYBRIDGE_API_TOKENS:
  QUERYBRIDGE_API_TOKENS=alice:<64-char-sha256-hex>,bob:<64-char-sha256-hex>

Generate a new token (printed once; store only the hash in .env):
  querybridge-token alice
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import sys
import threading
import time
from collections import deque

from .errors import ErrorCode, QueryBridgeError


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def parse_token_registry(raw_env: str) -> dict[str, str]:
    """Parse 'user1:sha256hex,user2:sha256hex' into {user: sha256_hex}."""
    registry: dict[str, str] = {}
    for entry in raw_env.split(","):
        item = entry.strip()
        if not item:
            continue
        if ":" not in item:
            raise QueryBridgeError(
                ErrorCode.CONFIGURATION_ERROR,
                "Invalid QUERYBRIDGE_API_TOKENS entry; expected 'username:sha256_hex'.",
            )
        user, digest = item.split(":", 1)
        user = user.strip()
        digest = digest.strip().lower()
        if not user or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise QueryBridgeError(
                ErrorCode.CONFIGURATION_ERROR,
                f"Invalid SHA-256 token digest for user '{user or '<empty>'}'.",
            )
        registry[user] = digest
    return registry


class BearerTokenAuthenticator:
    """Constant-time Bearer token verifier against SHA-256 digests."""

    def __init__(self, registry: dict[str, str]) -> None:
        if not registry:
            raise QueryBridgeError(
                ErrorCode.CONFIGURATION_ERROR,
                "QUERYBRIDGE_API_TOKENS must contain at least one 'username:sha256_hex' entry for HTTP mode.",
            )
        self._registry = dict(registry)

    def authenticate(self, authorization_header: str | None) -> str | None:
        if not authorization_header:
            return None
        parts = authorization_header.strip().split(" ", 1)
        if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
            return None
        candidate_digest = hash_token(parts[1].strip())
        matched_user: str | None = None
        # Compare against all entries to avoid early-exit timing leaks
        for user, expected_digest in self._registry.items():
            if hmac.compare_digest(candidate_digest, expected_digest):
                matched_user = user
        return matched_user


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-caller rate limiter (default 60 req / 60s)."""

    def __init__(self, max_requests: int = 60, window_seconds: float = 60.0) -> None:
        self._max_requests = max(1, max_requests)
        self._window_seconds = float(window_seconds)
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, caller_id: str) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            dq = self._buckets.setdefault(caller_id, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= self._max_requests:
                retry_after = max(1, int(self._window_seconds - (now - dq[0])))
                return False, retry_after
            dq.append(now)
            return True, 0


def generate_token_entry(username: str) -> tuple[str, str]:
    token = f"qbt_{secrets.token_urlsafe(32)}"
    digest = hash_token(token)
    return token, f"{username}:{digest}"


def cli() -> None:
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        sys.stderr.write("Usage: querybridge-token <username>\n")
        sys.exit(2)
    username = sys.argv[1].strip()
    token, env_entry = generate_token_entry(username)
    print(f"User: {username}")
    print(f"Give this access token to the user ONCE (do not commit):\n  {token}")
    print(f"\nAdd ONLY this hashed entry to querybridge/.env (comma-separated in QUERYBRIDGE_API_TOKENS):\n  {env_entry}")


if __name__ == "__main__":
    cli()

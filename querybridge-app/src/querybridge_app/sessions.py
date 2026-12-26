"""SQLite conversation & session service (§13.1).

Stores conversation history strictly outside PostgreSQL querybridge_dev.
Includes owner_id column so multi-user isolation can be enforced cleanly in M11.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .errors import AppError


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SessionStore:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    owner_id   TEXT NOT NULL DEFAULT 'local',
                    title      TEXT NOT NULL DEFAULT 'New conversation',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    message_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id      TEXT NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
                    role            TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content         TEXT NOT NULL,
                    tool_trace_json TEXT,
                    created_at      TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, message_id);
                """
            )

    def create_session(self, owner_id: str = "local", title: str = "New conversation") -> dict[str, Any]:
        sid = str(uuid.uuid4())
        now = _now_iso()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO sessions (session_id, owner_id, title, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (sid, owner_id, title[:120], now, now),
            )
        return {"session_id": sid, "owner_id": owner_id, "title": title[:120], "created_at": now, "updated_at": now}

    def list_sessions(self, owner_id: str = "local") -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT session_id, owner_id, title, created_at, updated_at "
                "FROM sessions WHERE owner_id = ? ORDER BY updated_at DESC LIMIT 100",
                (owner_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_session(self, session_id: str, owner_id: str = "local") -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT session_id, owner_id, title, created_at, updated_at "
                "FROM sessions WHERE session_id = ? AND owner_id = ?",
                (session_id, owner_id),
            ).fetchone()
            if not row:
                raise AppError("SESSION_NOT_FOUND", "Conversation session not found.", status_code=404)
            msgs = conn.execute(
                "SELECT message_id, role, content, tool_trace_json, created_at "
                "FROM messages WHERE session_id = ? ORDER BY message_id ASC",
                (session_id,),
            ).fetchall()
        result = dict(row)
        result["messages"] = [
            {
                "message_id": m["message_id"],
                "role": m["role"],
                "content": m["content"],
                "tool_trace": json.loads(m["tool_trace_json"]) if m["tool_trace_json"] else [],
                "created_at": m["created_at"],
            }
            for m in msgs
        ]
        return result

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        *,
        owner_id: str = "local",
        tool_trace: list[dict[str, Any]] | None = None,
    ) -> None:
        now = _now_iso()
        trace_json = json.dumps(tool_trace, ensure_ascii=False) if tool_trace else None
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT title FROM sessions WHERE session_id = ? AND owner_id = ?",
                (session_id, owner_id),
            ).fetchone()
            if not row:
                raise AppError("SESSION_NOT_FOUND", "Conversation session not found.", status_code=404)
            conn.execute(
                "INSERT INTO messages (session_id, role, content, tool_trace_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (session_id, role, content, trace_json, now),
            )
            if role == "user" and row["title"] == "New conversation":
                new_title = " ".join(content.split())[:60] or "New conversation"
                conn.execute(
                    "UPDATE sessions SET title = ?, updated_at = ? WHERE session_id = ?",
                    (new_title, now, session_id),
                )
            else:
                conn.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))

    def delete_session(self, session_id: str, owner_id: str = "local") -> None:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM sessions WHERE session_id = ? AND owner_id = ?",
                (session_id, owner_id),
            )
            if cur.rowcount == 0:
                raise AppError("SESSION_NOT_FOUND", "Conversation session not found.", status_code=404)

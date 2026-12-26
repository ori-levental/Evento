"""
Persistence layer for the standalone AI Assistant module.
Provides an in-memory repository for unit tests and a SQLite repository (evento_ai.db).
"""

from contextlib import contextmanager
import sqlite3
from datetime import datetime
from typing import Dict, Iterator, List

from .models import ChatMessage


class AIRepository:
    """In-memory chat history repository (used in unit tests)."""

    def __init__(self) -> None:
        self._messages: Dict[str, List[ChatMessage]] = {}

    def save_message(self, message: ChatMessage) -> ChatMessage:
        self._messages.setdefault(message.event_id, []).append(message)
        return message

    def list_by_event(self, event_id: str, limit: int = 50) -> List[ChatMessage]:
        items = list(self._messages.get(event_id, []))
        items.sort(key=lambda m: m.created_at)
        return items[-limit:] if limit > 0 else items

    def clear_by_event(self, event_id: str) -> int:
        existing = self._messages.pop(event_id, [])
        return len(existing)


class SQLiteAIRepository(AIRepository):
    """Persistent SQLite storage for AI chat messages (dedicated DB: evento_ai.db)."""

    def __init__(self, db_path: str = "evento_ai.db") -> None:
        super().__init__()
        self.db_path = db_path
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ai_messages (
                    message_id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_ai_messages_event_time ON ai_messages (event_id, created_at)"
            )

    @staticmethod
    def _row_to_message(row: sqlite3.Row) -> ChatMessage:
        return ChatMessage(
            message_id=row["message_id"],
            event_id=row["event_id"],
            user_id=row["user_id"],
            role=row["role"],
            content=row["content"],
            source=row["source"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def save_message(self, message: ChatMessage) -> ChatMessage:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ai_messages (message_id, event_id, user_id, role, content, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message.message_id,
                    message.event_id,
                    message.user_id,
                    message.role,
                    message.content,
                    message.source,
                    message.created_at.isoformat(),
                ),
            )
        return message

    def list_by_event(self, event_id: str, limit: int = 50) -> List[ChatMessage]:
        with self._connect() as conn:
            if limit > 0:
                rows = conn.execute(
                    """
                    SELECT message_id, event_id, user_id, role, content, source, created_at
                    FROM (
                        SELECT rowid AS _rid, message_id, event_id, user_id, role, content, source, created_at
                        FROM ai_messages
                        WHERE event_id = ?
                        ORDER BY created_at DESC, rowid DESC
                        LIMIT ?
                    )
                    ORDER BY created_at ASC, _rid ASC
                    """,
                    (event_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT message_id, event_id, user_id, role, content, source, created_at
                    FROM ai_messages
                    WHERE event_id = ?
                    ORDER BY created_at ASC, rowid ASC
                    """,
                    (event_id,),
                ).fetchall()
        return [self._row_to_message(r) for r in rows]

    def clear_by_event(self, event_id: str) -> int:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM ai_messages WHERE event_id = ?", (event_id,))
            return cursor.rowcount

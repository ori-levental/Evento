"""
Persistence layer for Event Task Management (in-memory + dedicated SQLite evento_tasks.db).
"""

from contextlib import contextmanager
import sqlite3
from datetime import datetime
from typing import Dict, Iterator, List, Optional

from .models import EventTask


class TaskRepository:
    def __init__(self) -> None:
        self._tasks: Dict[str, EventTask] = {}

    def save_task(self, task: EventTask) -> EventTask:
        self._tasks[task.task_id] = task
        return task

    def get_by_id(self, task_id: str) -> Optional[EventTask]:
        return self._tasks.get(task_id)

    def list_by_event(
        self,
        event_id: str,
        status: Optional[str] = None,
    ) -> List[EventTask]:
        items = [
            t for t in self._tasks.values()
            if t.event_id == event_id and (not status or t.status == status)
        ]
        items.sort(key=lambda t: (t.status == "done", t.due_date or "9999-12-31", t.created_at))
        return items

    def delete_task(self, task_id: str) -> bool:
        return self._tasks.pop(task_id, None) is not None

    def delete_by_event(self, event_id: str) -> int:
        keys = [k for k, t in self._tasks.items() if t.event_id == event_id]
        for k in keys:
            del self._tasks[k]
        return len(keys)


class SQLiteTaskRepository(TaskRepository):
    def __init__(self, db_path: str = "evento_tasks.db") -> None:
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
                CREATE TABLE IF NOT EXISTS event_tasks (
                    task_id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    title TEXT NOT NULL,
                    due_date TEXT NOT NULL DEFAULT '',
                    priority TEXT NOT NULL DEFAULT 'medium',
                    status TEXT NOT NULL DEFAULT 'todo',
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_event ON event_tasks (event_id)")

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> EventTask:
        return EventTask(
            task_id=row["task_id"],
            event_id=row["event_id"],
            created_by=row["created_by"],
            title=row["title"],
            due_date=row["due_date"],
            priority=row["priority"],
            status=row["status"],
            notes=row["notes"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def save_task(self, task: EventTask) -> EventTask:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO event_tasks (
                    task_id, event_id, created_by, title, due_date, priority, status, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task.task_id,
                    task.event_id,
                    task.created_by,
                    task.title,
                    task.due_date,
                    task.priority,
                    task.status,
                    task.notes,
                    task.created_at.isoformat(),
                    task.updated_at.isoformat(),
                ),
            )
        return task

    def get_by_id(self, task_id: str) -> Optional[EventTask]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM event_tasks WHERE task_id = ?", (task_id,)).fetchone()
        return self._row_to_task(row) if row else None

    def list_by_event(
        self,
        event_id: str,
        status: Optional[str] = None,
    ) -> List[EventTask]:
        clauses = ["event_id = ?"]
        params: List[str] = [event_id]
        if status:
            clauses.append("status = ?")
            params.append(status)
        sql = (
            f"SELECT * FROM event_tasks WHERE {' AND '.join(clauses)} "
            "ORDER BY CASE WHEN status = 'done' THEN 1 ELSE 0 END ASC, "
            "CASE WHEN due_date = '' THEN '9999-12-31' ELSE due_date END ASC, created_at ASC"
        )
        with self._connect() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [self._row_to_task(r) for r in rows]

    def delete_task(self, task_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM event_tasks WHERE task_id = ?", (task_id,))
            return cur.rowcount > 0

    def delete_by_event(self, event_id: str) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM event_tasks WHERE event_id = ?", (event_id,))
            return cur.rowcount

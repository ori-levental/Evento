"""
Repository layer for the standalone Event Collaboration module (Epic 10).
Provides In-Memory and SQLite implementations with zero dependencies on other modules.
"""

import sqlite3
import threading
from datetime import datetime
from typing import Dict, List, Optional

from .models import EventCollaborator


class CollaborationRepository:
    """In-memory repository for EventCollaborator entities."""

    def __init__(self) -> None:
        self._records: Dict[str, EventCollaborator] = {}

    def save_collaborator(self, record: EventCollaborator) -> EventCollaborator:
        self._records[record.collaboration_id] = record
        return record

    def get_by_event_and_email(
        self, event_id: str, collaborator_email: str
    ) -> Optional[EventCollaborator]:
        clean_event = event_id.strip()
        clean_email = collaborator_email.strip().lower()
        for rec in self._records.values():
            if rec.event_id == clean_event and rec.collaborator_email.lower() == clean_email:
                return rec
        return None

    def list_by_event(self, event_id: str) -> List[EventCollaborator]:
        clean_event = event_id.strip()
        items = [r for r in self._records.values() if r.event_id == clean_event]
        return sorted(items, key=lambda r: r.created_at)

    def list_by_collaborator_email(self, collaborator_email: str) -> List[EventCollaborator]:
        clean_email = collaborator_email.strip().lower()
        items = [r for r in self._records.values() if r.collaborator_email.lower() == clean_email]
        return sorted(items, key=lambda r: r.created_at)

    def remove_collaborator(self, event_id: str, collaborator_email: str) -> bool:
        existing = self.get_by_event_and_email(event_id, collaborator_email)
        if existing is None:
            return False
        del self._records[existing.collaboration_id]
        return True

    def delete_by_event(self, event_id: str) -> int:
        clean_event = event_id.strip()
        keys = [k for k, r in self._records.items() if r.event_id == clean_event]
        for k in keys:
            del self._records[k]
        return len(keys)

    def delete_by_collaborator_email(self, collaborator_email: str) -> int:
        clean_email = collaborator_email.strip().lower()
        keys = [k for k, r in self._records.items() if r.collaborator_email.lower() == clean_email]
        for k in keys:
            del self._records[k]
        return len(keys)

    def update_email_references(self, old_email: str, new_email: str) -> int:
        old_clean = old_email.strip().lower()
        new_clean = new_email.strip().lower()
        updated = 0
        for rec in self._records.values():
            changed = False
            if rec.owner_organizer_id.lower() == old_clean:
                rec.owner_organizer_id = new_clean
                changed = True
            if rec.collaborator_email.lower() == old_clean:
                rec.collaborator_email = new_clean
                changed = True
            if changed:
                updated += 1
        return updated


class SQLiteCollaborationRepository(CollaborationRepository):
    """SQLite-backed repository for persistent storage of EventCollaborator entities."""

    def __init__(self, db_path: str = ":memory:") -> None:
        super().__init__()
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._lock = threading.RLock()
        if db_path != ":memory:":
            self.conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self) -> None:
        with self._lock, self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS event_collaborators (
                    collaboration_id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL,
                    owner_organizer_id TEXT NOT NULL,
                    collaborator_email TEXT NOT NULL,
                    role TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(event_id, collaborator_email)
                )
                """
            )

    def save_collaborator(self, record: EventCollaborator) -> EventCollaborator:
        with self._lock, self.conn:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO event_collaborators (
                    collaboration_id, event_id, owner_organizer_id,
                    collaborator_email, role, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record.collaboration_id,
                    record.event_id.strip(),
                    record.owner_organizer_id.strip().lower(),
                    record.collaborator_email.strip().lower(),
                    record.role.strip(),
                    record.created_at.isoformat(),
                ),
            )
        return record

    def _row_to_record(self, row: tuple) -> EventCollaborator:
        return EventCollaborator(
            collaboration_id=row[0],
            event_id=row[1],
            owner_organizer_id=row[2],
            collaborator_email=row[3],
            role=row[4],
            created_at=datetime.fromisoformat(row[5]),
        )

    def get_by_event_and_email(
        self, event_id: str, collaborator_email: str
    ) -> Optional[EventCollaborator]:
        with self._lock:
            cur = self.conn.execute(
                "SELECT * FROM event_collaborators WHERE event_id = ? AND LOWER(collaborator_email) = LOWER(?)",
                (event_id.strip(), collaborator_email.strip()),
            )
            row = cur.fetchone()
            return self._row_to_record(row) if row else None

    def list_by_event(self, event_id: str) -> List[EventCollaborator]:
        with self._lock:
            cur = self.conn.execute(
                "SELECT * FROM event_collaborators WHERE event_id = ? ORDER BY created_at ASC",
                (event_id.strip(),),
            )
            return [self._row_to_record(row) for row in cur.fetchall()]

    def list_by_collaborator_email(self, collaborator_email: str) -> List[EventCollaborator]:
        with self._lock:
            cur = self.conn.execute(
                "SELECT * FROM event_collaborators WHERE LOWER(collaborator_email) = LOWER(?) ORDER BY created_at ASC",
                (collaborator_email.strip(),),
            )
            return [self._row_to_record(row) for row in cur.fetchall()]

    def remove_collaborator(self, event_id: str, collaborator_email: str) -> bool:
        with self._lock, self.conn:
            cur = self.conn.execute(
                "DELETE FROM event_collaborators WHERE event_id = ? AND LOWER(collaborator_email) = LOWER(?)",
                (event_id.strip(), collaborator_email.strip()),
            )
            return cur.rowcount > 0

    def delete_by_event(self, event_id: str) -> int:
        with self._lock, self.conn:
            cur = self.conn.execute(
                "DELETE FROM event_collaborators WHERE event_id = ?",
                (event_id.strip(),),
            )
            return cur.rowcount

    def delete_by_collaborator_email(self, collaborator_email: str) -> int:
        with self._lock, self.conn:
            cur = self.conn.execute(
                "DELETE FROM event_collaborators WHERE LOWER(collaborator_email) = LOWER(?)",
                (collaborator_email.strip(),),
            )
            return cur.rowcount

    def update_email_references(self, old_email: str, new_email: str) -> int:
        old_clean = old_email.strip().lower()
        new_clean = new_email.strip().lower()
        with self._lock, self.conn:
            c1 = self.conn.execute(
                "UPDATE event_collaborators SET owner_organizer_id = ? WHERE LOWER(owner_organizer_id) = LOWER(?)",
                (new_clean, old_clean),
            )
            c2 = self.conn.execute(
                "UPDATE event_collaborators SET collaborator_email = ? WHERE LOWER(collaborator_email) = LOWER(?)",
                (new_clean, old_clean),
            )
            return c1.rowcount + c2.rowcount


"""
Repository layer for the standalone Core Event Management module (Epic 2).
Provides In-Memory and SQLite implementations with zero dependencies on other modules.
"""

import sqlite3
import threading
from datetime import date, datetime
from typing import Dict, List, Optional

from .models import Event


class EventRepository:
    """In-memory repository for Event entities."""

    def __init__(self) -> None:
        self._events_by_id: Dict[str, Event] = {}

    def save_event(self, event: Event) -> Event:
        self._events_by_id[event.event_id] = event
        return event

    def get_by_id(self, event_id: str) -> Optional[Event]:
        return self._events_by_id.get(event_id)

    def get_by_public_rsvp_token(self, token: str) -> Optional[Event]:
        clean = (token or "").strip()
        if not clean:
            return None
        for ev in self._events_by_id.values():
            if ev.public_rsvp_token == clean:
                return ev
        return None

    def list_by_organizer(self, organizer_id: str) -> List[Event]:
        clean_org_id = organizer_id.strip()
        events = [
            ev for ev in self._events_by_id.values() if ev.organizer_id == clean_org_id
        ]
        return sorted(events, key=lambda e: (e.event_date, e.created_at))

    def delete_event(self, event_id: str) -> bool:
        if event_id in self._events_by_id:
            del self._events_by_id[event_id]
            return True
        return False

    def reassign_organizer(self, old_email: str, new_email: str) -> int:
        old_clean = old_email.strip().lower()
        new_clean = new_email.strip().lower()
        count = 0
        for ev in self._events_by_id.values():
            if ev.organizer_id.strip().lower() == old_clean:
                ev.organizer_id = new_clean
                count += 1
        return count


class SQLiteEventRepository(EventRepository):
    """SQLite-backed repository for persistent storage of Event entities."""

    COLUMNS = (
        "event_id, organizer_id, name, event_type, event_date, expected_attendees, "
        "public_rsvp_token, public_rsvp_max_guests, created_at, updated_at"
    )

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
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    organizer_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    event_date TEXT NOT NULL,
                    expected_attendees INTEGER NOT NULL,
                    public_rsvp_token TEXT NOT NULL DEFAULT '',
                    public_rsvp_max_guests INTEGER,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            existing_cols = {row[1] for row in self.conn.execute("PRAGMA table_info(events)").fetchall()}
            if "public_rsvp_token" not in existing_cols:
                self.conn.execute("ALTER TABLE events ADD COLUMN public_rsvp_token TEXT NOT NULL DEFAULT ''")
            if "public_rsvp_max_guests" not in existing_cols:
                self.conn.execute("ALTER TABLE events ADD COLUMN public_rsvp_max_guests INTEGER")
            self.conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_events_public_token ON events (public_rsvp_token)"
            )

    def save_event(self, event: Event) -> Event:
        with self._lock, self.conn:
            self.conn.execute(
                f"""
                INSERT OR REPLACE INTO events ({self.COLUMNS})
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.organizer_id.strip(),
                    event.name.strip(),
                    event.event_type.strip(),
                    event.event_date.isoformat(),
                    event.expected_attendees,
                    (event.public_rsvp_token or "").strip(),
                    event.public_rsvp_max_guests,
                    event.created_at.isoformat(),
                    event.updated_at.isoformat(),
                ),
            )
        return event

    def _row_to_event(self, row: tuple) -> Event:
        return Event(
            event_id=row[0],
            organizer_id=row[1],
            name=row[2],
            event_type=row[3],
            event_date=date.fromisoformat(row[4]),
            expected_attendees=int(row[5]),
            public_rsvp_token=row[6] or "",
            public_rsvp_max_guests=int(row[7]) if row[7] is not None else None,
            created_at=datetime.fromisoformat(row[8]),
            updated_at=datetime.fromisoformat(row[9]),
        )

    def get_by_id(self, event_id: str) -> Optional[Event]:
        with self._lock:
            cur = self.conn.execute(
                f"SELECT {self.COLUMNS} FROM events WHERE event_id = ?", (event_id,)
            )
            row = cur.fetchone()
            return self._row_to_event(row) if row else None

    def get_by_public_rsvp_token(self, token: str) -> Optional[Event]:
        clean = (token or "").strip()
        if not clean:
            return None
        with self._lock:
            cur = self.conn.execute(
                f"SELECT {self.COLUMNS} FROM events WHERE public_rsvp_token = ?", (clean,)
            )
            row = cur.fetchone()
            return self._row_to_event(row) if row else None

    def list_by_organizer(self, organizer_id: str) -> List[Event]:
        with self._lock:
            cur = self.conn.execute(
                f"SELECT {self.COLUMNS} FROM events WHERE organizer_id = ? ORDER BY event_date ASC, created_at ASC",
                (organizer_id.strip(),),
            )
            return [self._row_to_event(row) for row in cur.fetchall()]

    def delete_event(self, event_id: str) -> bool:
        with self._lock, self.conn:
            cur = self.conn.execute(
                "DELETE FROM events WHERE event_id = ?", (event_id,)
            )
            return cur.rowcount > 0

    def reassign_organizer(self, old_email: str, new_email: str) -> int:
        with self._lock, self.conn:
            cur = self.conn.execute(
                "UPDATE events SET organizer_id = ? WHERE LOWER(organizer_id) = LOWER(?)",
                (new_email.strip().lower(), old_email.strip().lower()),
            )
            return cur.rowcount


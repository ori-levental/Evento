"""
Persistence layer for Guest Management (in-memory + dedicated SQLite evento_guests.db).
"""

import sqlite3
from datetime import datetime
from typing import Dict, List, Optional

from .models import Guest


class GuestRepository:
    def __init__(self) -> None:
        self._guests: Dict[str, Guest] = {}

    def save_guest(self, guest: Guest) -> Guest:
        self._guests[guest.guest_id] = guest
        return guest

    def get_by_id(self, guest_id: str) -> Optional[Guest]:
        return self._guests.get(guest_id)

    def get_by_token(self, rsvp_token: str) -> Optional[Guest]:
        for g in self._guests.values():
            if g.rsvp_token == rsvp_token:
                return g
        return None

    def list_by_event(
        self,
        event_id: str,
        rsvp_status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Guest]:
        q = (search or "").strip().lower()
        result = [
            g for g in self._guests.values()
            if g.event_id == event_id
            and (not rsvp_status or g.rsvp_status == rsvp_status)
            and (not q or q in g.name.lower() or q in g.email.lower() or q in g.phone.lower())
        ]
        result.sort(key=lambda g: g.created_at)
        return result

    def delete_guest(self, guest_id: str) -> bool:
        return self._guests.pop(guest_id, None) is not None

    def delete_by_event(self, event_id: str) -> int:
        keys = [k for k, g in self._guests.items() if g.event_id == event_id]
        for k in keys:
            del self._guests[k]
        return len(keys)


class SQLiteGuestRepository(GuestRepository):
    def __init__(self, db_path: str = "evento_guests.db") -> None:
        super().__init__()
        self.db_path = db_path
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS guests (
                    guest_id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL DEFAULT '',
                    phone TEXT NOT NULL DEFAULT '',
                    rsvp_status TEXT NOT NULL DEFAULT 'pending',
                    plus_ones INTEGER NOT NULL DEFAULT 0,
                    dietary_notes TEXT NOT NULL DEFAULT '',
                    rsvp_token TEXT NOT NULL UNIQUE,
                    max_guests INTEGER,
                    attending_count INTEGER NOT NULL DEFAULT 0,
                    declined_count INTEGER NOT NULL DEFAULT 0,
                    maybe_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(guests)").fetchall()}
            migrations = (
                ("max_guests", "INTEGER"),
                ("attending_count", "INTEGER NOT NULL DEFAULT 0"),
                ("declined_count", "INTEGER NOT NULL DEFAULT 0"),
                ("maybe_count", "INTEGER NOT NULL DEFAULT 0"),
            )
            for col_name, col_def in migrations:
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE guests ADD COLUMN {col_name} {col_def}")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_guests_event ON guests (event_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_guests_token ON guests (rsvp_token)")

    @staticmethod
    def _row_to_guest(row: sqlite3.Row) -> Guest:
        keys = set(row.keys())
        raw_max = row["max_guests"] if "max_guests" in keys else None
        return Guest(
            guest_id=row["guest_id"],
            event_id=row["event_id"],
            created_by=row["created_by"],
            name=row["name"],
            email=row["email"],
            phone=row["phone"],
            rsvp_status=row["rsvp_status"],
            plus_ones=int(row["plus_ones"]),
            dietary_notes=row["dietary_notes"],
            rsvp_token=row["rsvp_token"],
            max_guests=int(raw_max) if raw_max is not None else None,
            attending_count=int(row["attending_count"]) if "attending_count" in keys else 0,
            declined_count=int(row["declined_count"]) if "declined_count" in keys else 0,
            maybe_count=int(row["maybe_count"]) if "maybe_count" in keys else 0,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def save_guest(self, guest: Guest) -> Guest:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO guests (
                        guest_id, event_id, created_by, name, email, phone,
                        rsvp_status, plus_ones, dietary_notes, rsvp_token,
                        max_guests, attending_count, declined_count, maybe_count,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        guest.guest_id,
                        guest.event_id,
                        guest.created_by,
                        guest.name,
                        guest.email,
                        guest.phone,
                        guest.rsvp_status,
                        guest.plus_ones,
                        guest.dietary_notes,
                        guest.rsvp_token,
                        guest.max_guests,
                        int(guest.attending_count),
                        int(guest.declined_count),
                        int(guest.maybe_count),
                        guest.created_at.isoformat(),
                        guest.updated_at.isoformat(),
                    ),
                )
        finally:
            conn.close()
        return guest

    def get_by_id(self, guest_id: str) -> Optional[Guest]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM guests WHERE guest_id = ?", (guest_id,)).fetchone()
        return self._row_to_guest(row) if row else None

    def get_by_token(self, rsvp_token: str) -> Optional[Guest]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM guests WHERE rsvp_token = ?", (rsvp_token,)).fetchone()
        return self._row_to_guest(row) if row else None

    def list_by_event(
        self,
        event_id: str,
        rsvp_status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Guest]:
        clauses = ["event_id = ?"]
        params: List[str] = [event_id]
        if rsvp_status:
            clauses.append("rsvp_status = ?")
            params.append(rsvp_status)
        if search and search.strip():
            like = f"%{search.strip().lower()}%"
            clauses.append("(LOWER(name) LIKE ? OR LOWER(email) LIKE ? OR LOWER(phone) LIKE ?)")
            params.extend([like, like, like])
        sql = f"SELECT * FROM guests WHERE {' AND '.join(clauses)} ORDER BY created_at ASC"
        with self._connect() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [self._row_to_guest(r) for r in rows]

    def delete_guest(self, guest_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM guests WHERE guest_id = ?", (guest_id,))
            return cur.rowcount > 0

    def delete_by_event(self, event_id: str) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM guests WHERE event_id = ?", (event_id,))
            return cur.rowcount

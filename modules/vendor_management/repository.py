"""
Repository layer for the standalone Vendor Management module.
In-Memory and SQLite implementations, zero dependencies on other modules.
"""

import sqlite3
import threading
from datetime import datetime
from typing import Dict, List, Optional

from .models import Vendor


class VendorRepository:
    """In-memory repository for Vendor entities."""

    def __init__(self) -> None:
        self._by_id: Dict[str, Vendor] = {}

    def save_vendor(self, vendor: Vendor) -> Vendor:
        self._by_id[vendor.vendor_id] = vendor
        return vendor

    def get_by_id(self, vendor_id: str) -> Optional[Vendor]:
        return self._by_id.get(vendor_id)

    def list_by_event(self, event_id: str, category: Optional[str] = None) -> List[Vendor]:
        items = [
            v for v in self._by_id.values()
            if v.event_id == event_id and (not category or v.category == category)
        ]
        return sorted(items, key=lambda v: (v.category, v.name.lower()))

    def delete_vendor(self, vendor_id: str) -> bool:
        return self._by_id.pop(vendor_id, None) is not None

    def delete_by_event(self, event_id: str) -> int:
        keys = [k for k, v in self._by_id.items() if v.event_id == event_id]
        for k in keys:
            del self._by_id[k]
        return len(keys)


class SQLiteVendorRepository(VendorRepository):
    """SQLite-backed repository for persistent storage of Vendor entities."""

    COLUMNS = (
        "vendor_id, event_id, created_by, name, category, phone, email, notes, "
        "quoted_price, deposit, payment_status, is_selected, created_at, updated_at"
    )

    def __init__(self, db_path: str = ":memory:") -> None:
        super().__init__()
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._lock = threading.RLock()
        if db_path != ":memory:":
            self.conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self) -> None:
        with self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS vendors (
                    vendor_id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    phone TEXT NOT NULL DEFAULT '',
                    email TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    quoted_price REAL NOT NULL DEFAULT 0,
                    deposit REAL NOT NULL DEFAULT 0,
                    payment_status TEXT NOT NULL DEFAULT 'not_paid',
                    is_selected INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            existing_cols = {row[1] for row in self.conn.execute("PRAGMA table_info(vendors)").fetchall()}
            if "is_selected" not in existing_cols:
                self.conn.execute("ALTER TABLE vendors ADD COLUMN is_selected INTEGER NOT NULL DEFAULT 0")
            self.conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_vendors_event ON vendors (event_id, category)"
            )

    def save_vendor(self, vendor: Vendor) -> Vendor:
        with self._lock, self.conn:
            self.conn.execute(
                f"INSERT OR REPLACE INTO vendors ({self.COLUMNS}) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    vendor.vendor_id, vendor.event_id, vendor.created_by,
                    vendor.name, vendor.category, vendor.phone, vendor.email,
                    vendor.notes, vendor.quoted_price, vendor.deposit,
                    vendor.payment_status, 1 if vendor.is_selected else 0,
                    vendor.created_at.isoformat(), vendor.updated_at.isoformat(),
                ),
            )
        return vendor

    @staticmethod
    def _row_to_vendor(row: tuple) -> Vendor:
        return Vendor(
            vendor_id=row[0], event_id=row[1], created_by=row[2], name=row[3],
            category=row[4], phone=row[5], email=row[6], notes=row[7],
            quoted_price=float(row[8]), deposit=float(row[9]),
            payment_status=row[10],
            is_selected=bool(row[11]),
            created_at=datetime.fromisoformat(row[12]),
            updated_at=datetime.fromisoformat(row[13]),
        )

    def get_by_id(self, vendor_id: str) -> Optional[Vendor]:
        with self._lock:
            row = self.conn.execute(
                f"SELECT {self.COLUMNS} FROM vendors WHERE vendor_id = ?", (vendor_id,)
            ).fetchone()
            return self._row_to_vendor(row) if row else None

    def list_by_event(self, event_id: str, category: Optional[str] = None) -> List[Vendor]:
        sql = f"SELECT {self.COLUMNS} FROM vendors WHERE event_id = ?"
        params: tuple = (event_id,)
        if category:
            sql += " AND category = ?"
            params += (category,)
        sql += " ORDER BY category ASC, name COLLATE NOCASE ASC"
        with self._lock:
            return [self._row_to_vendor(r) for r in self.conn.execute(sql, params).fetchall()]

    def delete_vendor(self, vendor_id: str) -> bool:
        with self._lock, self.conn:
            cur = self.conn.execute("DELETE FROM vendors WHERE vendor_id = ?", (vendor_id,))
            return cur.rowcount > 0

    def delete_by_event(self, event_id: str) -> int:
        with self._lock, self.conn:
            cur = self.conn.execute("DELETE FROM vendors WHERE event_id = ?", (event_id,))
            return cur.rowcount

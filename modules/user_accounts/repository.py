"""
Repository layer for the User Accounts module (Epic 1).
Provides isolated storage (In-Memory and SQLite implementations) with zero external dependencies.
Stores first_name, last_name, email, one-way password hash/salt, reset codes, and user sessions.
"""

import sqlite3
import threading
from datetime import datetime
from typing import Dict, Optional

from .models import PasswordResetCode, User, UserSession


class UserRepository:
    """In-memory repository for User, PasswordResetCode, and UserSession entities."""

    def __init__(self) -> None:
        self._users_by_id: Dict[str, User] = {}
        self._users_by_email: Dict[str, User] = {}
        self._reset_codes_by_email: Dict[str, PasswordResetCode] = {}
        self._sessions_by_token: Dict[str, UserSession] = {}

    def save_user(self, user: User) -> User:
        stale_emails = [
            k for k, v in self._users_by_email.items() if v.user_id == user.user_id
        ]
        for k in stale_emails:
            del self._users_by_email[k]

        email_key = user.email.strip().lower()
        self._users_by_id[user.user_id] = user
        self._users_by_email[email_key] = user
        return user

    def get_by_email(self, email: str) -> Optional[User]:
        return self._users_by_email.get(email.strip().lower())

    def get_by_id(self, user_id: str) -> Optional[User]:
        return self._users_by_id.get(user_id)

    def delete_user(self, user_id: str) -> bool:
        user = self._users_by_id.pop(user_id, None)
        if user is None:
            return False
        email_key = user.email.strip().lower()
        self._users_by_email.pop(email_key, None)
        self._reset_codes_by_email.pop(email_key, None)
        self.invalidate_user_sessions(user_id)
        return True

    def save_reset_code(self, reset_code: PasswordResetCode) -> None:
        self._reset_codes_by_email[reset_code.email.strip().lower()] = reset_code

    def get_reset_code(self, email: str) -> Optional[PasswordResetCode]:
        return self._reset_codes_by_email.get(email.strip().lower())

    def save_session(self, session: UserSession) -> UserSession:
        self._sessions_by_token[session.session_token] = session
        return session

    def get_session(self, session_token: str) -> Optional[UserSession]:
        return self._sessions_by_token.get(session_token)

    def invalidate_user_sessions(self, user_id: str) -> None:
        for session in self._sessions_by_token.values():
            if session.user_id == user_id:
                session.is_active = False


class SQLiteUserRepository(UserRepository):
    """SQLite-backed repository for persistent storage of users, reset codes, and sessions."""

    def __init__(self, db_path: str = ":memory:") -> None:
        super().__init__()
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._lock = threading.RLock()
        if db_path != ":memory:":
            self.conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    def _create_tables(self) -> None:
        with self._lock, self.conn:
            # Auto-migrate if an older schema with a legacy 'username' column exists
            cur = self.conn.execute("PRAGMA table_info(users)")
            existing_cols = [col[1] for col in cur.fetchall()]
            if "username" in existing_cols:
                self.conn.execute("ALTER TABLE users RENAME TO users_legacy")
                self.conn.execute(
                    """
                    CREATE TABLE users (
                        user_id TEXT PRIMARY KEY,
                        first_name TEXT NOT NULL,
                        last_name TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        password_salt TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                self.conn.execute(
                    """
                    INSERT OR IGNORE INTO users (
                        user_id, first_name, last_name, email,
                        password_hash, password_salt, created_at
                    )
                    SELECT user_id, first_name, last_name, email,
                           password_hash, password_salt, created_at
                    FROM users_legacy
                    """
                )
                self.conn.execute("DROP TABLE users_legacy")
            else:
                self.conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        user_id TEXT PRIMARY KEY,
                        first_name TEXT NOT NULL,
                        last_name TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        password_salt TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS password_reset_codes (
                    email TEXT PRIMARY KEY,
                    code_hash TEXT NOT NULL,
                    code_salt TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    used INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_sessions (
                    session_token TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                )
                """
            )

    def save_user(self, user: User) -> User:
        with self._lock, self.conn:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO users (
                    user_id, first_name, last_name, email,
                    password_hash, password_salt, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user.user_id,
                    user.first_name.strip(),
                    user.last_name.strip(),
                    user.email.strip().lower(),
                    user.password_hash,
                    user.password_salt,
                    user.created_at.isoformat(),
                ),
            )
        return user

    def _row_to_user(self, row: tuple) -> User:
        return User(
            user_id=row[0],
            first_name=row[1],
            last_name=row[2],
            email=row[3],
            password_hash=row[4],
            password_salt=row[5],
            created_at=datetime.fromisoformat(row[6]),
        )

    def get_by_email(self, email: str) -> Optional[User]:
        with self._lock:
            cur = self.conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = LOWER(?)",
                (email.strip(),),
            )
            row = cur.fetchone()
            return self._row_to_user(row) if row else None

    def get_by_id(self, user_id: str) -> Optional[User]:
        with self._lock:
            cur = self.conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
            row = cur.fetchone()
            return self._row_to_user(row) if row else None

    def delete_user(self, user_id: str) -> bool:
        with self._lock, self.conn:
            user = self.get_by_id(user_id)
            if user is None:
                return False
            self.conn.execute(
                "DELETE FROM password_reset_codes WHERE LOWER(email) = LOWER(?)",
                (user.email,),
            )
            self.conn.execute(
                "UPDATE user_sessions SET is_active = 0 WHERE user_id = ?",
                (user_id,),
            )
            cur = self.conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
            return cur.rowcount > 0

    def save_reset_code(self, reset_code: PasswordResetCode) -> None:
        with self._lock, self.conn:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO password_reset_codes (
                    email, code_hash, code_salt, expires_at, used, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    reset_code.email.strip().lower(),
                    reset_code.code_hash,
                    reset_code.code_salt,
                    reset_code.expires_at.isoformat(),
                    1 if reset_code.used else 0,
                    reset_code.created_at.isoformat(),
                ),
            )

    def get_reset_code(self, email: str) -> Optional[PasswordResetCode]:
        with self._lock:
            cur = self.conn.execute(
                "SELECT email, code_hash, code_salt, expires_at, used, created_at "
                "FROM password_reset_codes WHERE LOWER(email) = LOWER(?)",
                (email.strip(),),
            )
            row = cur.fetchone()
            if not row:
                return None
            return PasswordResetCode(
                email=row[0],
                code_hash=row[1],
                code_salt=row[2],
                expires_at=datetime.fromisoformat(row[3]),
                used=bool(row[4]),
                created_at=datetime.fromisoformat(row[5]),
            )

    def save_session(self, session: UserSession) -> UserSession:
        with self._lock, self.conn:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO user_sessions (
                    session_token, user_id, expires_at, is_active, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session.session_token,
                    session.user_id,
                    session.expires_at.isoformat(),
                    1 if session.is_active else 0,
                    session.created_at.isoformat(),
                ),
            )
        return session

    def get_session(self, session_token: str) -> Optional[UserSession]:
        with self._lock:
            cur = self.conn.execute(
                "SELECT session_token, user_id, expires_at, is_active, created_at "
                "FROM user_sessions WHERE session_token = ?",
                (session_token,),
            )
            row = cur.fetchone()
            if not row:
                return None
            return UserSession(
                session_token=row[0],
                user_id=row[1],
                expires_at=datetime.fromisoformat(row[2]),
                is_active=bool(row[3]),
                created_at=datetime.fromisoformat(row[4]),
            )

    def invalidate_user_sessions(self, user_id: str) -> None:
        with self._lock, self.conn:
            self.conn.execute(
                "UPDATE user_sessions SET is_active = 0 WHERE user_id = ?",
                (user_id,),
            )

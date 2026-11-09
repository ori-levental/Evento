"""
Data models for the standalone User Accounts module (Epic 1).
Zero dependencies on other project modules.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """Represents a registered user in Evento (authenticated via email and password)."""
    user_id: str
    first_name: str
    last_name: str
    email: str
    password_hash: str
    password_salt: str
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PasswordResetCode:
    """Represents a temporary one-time code sent to the user's email for password reset or credential changes."""
    email: str
    code_hash: str
    code_salt: str
    expires_at: datetime
    used: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)

    def is_expired(self, now: Optional[datetime] = None) -> bool:
        check_time = now or datetime.utcnow()
        return check_time >= self.expires_at


@dataclass
class UserSession:
    """Represents an active login session for a user, supporting login verification and logout."""
    session_token: str
    user_id: str
    expires_at: datetime
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)

    def is_valid(self, now: Optional[datetime] = None) -> bool:
        check_time = now or datetime.utcnow()
        return self.is_active and check_time < self.expires_at

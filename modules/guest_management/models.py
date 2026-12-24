"""
Domain models for Guest Management & Public RSVP Portal (Epics #1 & #21).
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

RSVP_STATUSES = ("pending", "attending", "declined", "maybe")


@dataclass
class Guest:
    guest_id: str
    event_id: str
    created_by: str
    name: str
    email: str = ""
    phone: str = ""
    rsvp_status: str = "pending"
    plus_ones: int = 0
    dietary_notes: str = ""
    rsvp_token: str = ""
    max_guests: Optional[int] = None  # None = unlimited (∞)
    attending_count: int = 0
    declined_count: int = 0
    maybe_count: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self) -> None:
        if self.attending_count == 0 and self.declined_count == 0 and self.maybe_count == 0:
            if self.rsvp_status == "attending":
                self.attending_count = 1 + max(int(self.plus_ones), 0)
            elif self.rsvp_status == "declined":
                self.declined_count = 1
            elif self.rsvp_status == "maybe":
                self.maybe_count = 1

    @property
    def headcount(self) -> int:
        return max(int(self.attending_count), 0)

    @property
    def responded_count(self) -> int:
        return (
            max(int(self.attending_count), 0)
            + max(int(self.declined_count), 0)
            + max(int(self.maybe_count), 0)
        )

    @property
    def unanswered_count(self) -> Optional[int]:
        if self.max_guests is None:
            return None
        return max(int(self.max_guests) - self.responded_count, 0)

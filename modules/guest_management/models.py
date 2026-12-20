"""
Domain models for Guest Management & Public RSVP Portal (Epics #1 & #21).
"""

from dataclasses import dataclass, field
from datetime import datetime

RSVP_STATUSES = ("pending", "attending", "declined")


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
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def headcount(self) -> int:
        if self.rsvp_status != "attending":
            return 0
        return 1 + max(int(self.plus_ones), 0)

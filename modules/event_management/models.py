"""
Data models for the standalone Core Event Management module (Epic 2).
Zero dependencies on other project modules.
"""

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


def _default_public_token() -> str:
    return uuid.uuid4().hex[:16]


@dataclass
class Event:
    """
    Represents a private event in Evento (Epic 2 - Core Event Management).
    Matches Scenario 1 & Objective 1.1 required fields:
    - event_id: Unique event identifier
    - organizer_id: Identifier of the event organizer (decoupled string ID)
    - name: Event name
    - event_type: Type of event (e.g., Birthday, Wedding, Party, Family Gathering)
    - event_date: Scheduled date of the event
    - expected_attendees: Planned number of attendees
    - public_rsvp_token: Open shareable registration token for self-signup
    - public_rsvp_max_guests: Per-registrant max guest quota (None = unlimited)
    """
    event_id: str
    organizer_id: str
    name: str
    event_type: str
    event_date: date
    expected_attendees: int
    public_rsvp_token: str = field(default_factory=_default_public_token)
    public_rsvp_max_guests: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


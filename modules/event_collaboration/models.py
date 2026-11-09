"""
Data models for the standalone Event Collaboration module (Epic 10).
Enables sharing an event with additional registered organizers.
Zero dependencies on other project modules.
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class EventCollaborator:
    """
    Represents a collaboration link sharing an event with an additional organizer.
    - collaboration_id: Unique identifier for this collaboration record
    - event_id: Identifier of the shared event (decoupled string ID)
    - owner_organizer_id: Email/ID of the primary event owner who shared the event
    - collaborator_email: Email of the co-organizer receiving access
    - role: Collaboration role ('co_organizer' or 'viewer')
    - created_at: Timestamp when the collaborator was added
    """
    collaboration_id: str
    event_id: str
    owner_organizer_id: str
    collaborator_email: str
    role: str = "co_organizer"
    created_at: datetime = field(default_factory=datetime.utcnow)


"""
Standalone Core Event Management package (Epic 2).
Zero dependencies on other project modules.
"""

from .models import Event
from .repository import EventRepository, SQLiteEventRepository
from .service import EventManagementService, EventNotFoundError, EventPermissionError
from .validators import EventValidationError, parse_event_date, validate_event_data

__all__ = [
    "Event",
    "EventRepository",
    "SQLiteEventRepository",
    "EventManagementService",
    "EventNotFoundError",
    "EventPermissionError",
    "EventValidationError",
    "parse_event_date",
    "validate_event_data",
]


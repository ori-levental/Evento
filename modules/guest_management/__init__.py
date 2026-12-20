"""
Standalone Guest Management & Public RSVP Portal package
(Epics #1 & #21, User Scenarios 2 & 6).
Zero dependencies on other project modules.
"""

from .models import RSVP_STATUSES, Guest
from .repository import GuestRepository, SQLiteGuestRepository
from .service import (
    AccessChecker,
    GuestManagementService,
    GuestNotFoundError,
    GuestPermissionError,
)
from .validators import GuestValidationError, validate_guest_data, validate_rsvp_response

__all__ = [
    "RSVP_STATUSES",
    "Guest",
    "GuestRepository",
    "SQLiteGuestRepository",
    "AccessChecker",
    "GuestManagementService",
    "GuestNotFoundError",
    "GuestPermissionError",
    "GuestValidationError",
    "validate_guest_data",
    "validate_rsvp_response",
]

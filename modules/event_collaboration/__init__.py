"""
Standalone Event Collaboration package (Epic 10).
Zero dependencies on other project modules.
"""

from .models import EventCollaborator
from .repository import CollaborationRepository, SQLiteCollaborationRepository
from .service import (
    CollaborationNotFoundError,
    CollaborationPermissionError,
    DuplicateCollaboratorError,
    EventCollaborationService,
)
from .validators import CollaborationValidationError, validate_collaboration_data

__all__ = [
    "EventCollaborator",
    "CollaborationRepository",
    "SQLiteCollaborationRepository",
    "EventCollaborationService",
    "DuplicateCollaboratorError",
    "CollaborationNotFoundError",
    "CollaborationPermissionError",
    "CollaborationValidationError",
    "validate_collaboration_data",
]


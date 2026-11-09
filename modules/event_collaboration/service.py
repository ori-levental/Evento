"""
Business logic service for the standalone Event Collaboration module (Epic 10).
Enables event owners to share events with additional registered organizers,
list collaborators, check shared access, and revoke access.
Zero dependencies on other project modules.
"""

import uuid
from typing import Callable, List, Optional

from .models import EventCollaborator
from .repository import CollaborationRepository
from .validators import CollaborationValidationError, validate_collaboration_data


class DuplicateCollaboratorError(Exception):
    """Raised when a collaborator is already added to the specified event."""


class CollaborationNotFoundError(Exception):
    """Raised when attempting to modify or remove a non-existent collaboration."""


class CollaborationPermissionError(Exception):
    """Raised when a user who is not the event owner tries to manage collaborators."""


EmailSenderFunc = Callable[[str, str, str], None]


def default_console_email_sender(recipient_email: str, subject: str, body: str) -> None:
    print(f"[COLLAB EMAIL -> {recipient_email}] Subject: {subject} | {body}")


class EventCollaborationService:
    """
    Standalone service for Event Collaboration (Epic 10).
    Completely decoupled from other Evento modules.
    """

    def __init__(
        self,
        repository: Optional[CollaborationRepository] = None,
        email_sender: Optional[EmailSenderFunc] = None,
    ) -> None:
        self.repository = repository or CollaborationRepository()
        self.email_sender = email_sender or default_console_email_sender

    def add_collaborator(
        self,
        event_id: str,
        owner_organizer_id: str,
        collaborator_email: str,
        role: str = "co_organizer",
    ) -> EventCollaborator:
        """
        Shares an event with an additional organizer (collaborator_email) and sends an email notification.
        """
        validate_collaboration_data(
            event_id=event_id,
            owner_organizer_id=owner_organizer_id,
            collaborator_email=collaborator_email,
            role=role,
        )

        clean_event = event_id.strip()
        clean_owner = owner_organizer_id.strip().lower()
        clean_collab = collaborator_email.strip().lower()

        existing = self.repository.get_by_event_and_email(clean_event, clean_collab)
        if existing is not None:
            raise DuplicateCollaboratorError("מארגן זה כבר מוגדר כשותף באירוע.")

        record = EventCollaborator(
            collaboration_id=str(uuid.uuid4()),
            event_id=clean_event,
            owner_organizer_id=clean_owner,
            collaborator_email=clean_collab,
            role=role,
        )
        saved = self.repository.save_collaborator(record)

        role_label = "מארגן שותף" if role == "co_organizer" else "צופה"
        subject = "Evento - שותפת באירוע חדש"
        body = (
            f"שלום,\n"
            f"המארגן {clean_owner} שיתף איתך אירוע במערכת Evento בהרשאת {role_label}.\n"
            f"כעת באפשרותך להיכנס למערכת ולצפות באירוע תחת 'אירועים ששותפו איתי'."
        )
        self.email_sender(clean_collab, subject, body)
        return saved

    def list_event_collaborators(self, event_id: str) -> List[EventCollaborator]:
        """Returns all collaborators associated with the given event_id."""
        if not event_id or not event_id.strip():
            raise CollaborationValidationError(["מזהה אירוע (event_id) הוא שדה חובה."])
        return self.repository.list_by_event(event_id)

    def list_shared_events_for_organizer(self, collaborator_email: str) -> List[EventCollaborator]:
        """Returns all collaboration records where the given organizer email is a collaborator."""
        if not collaborator_email or not collaborator_email.strip():
            raise CollaborationValidationError(["כתובת אימייל של מארגן היא שדה חובה."])
        return self.repository.list_by_collaborator_email(collaborator_email)

    def has_event_access(
        self,
        event_id: str,
        user_email: str,
        owner_organizer_id: Optional[str] = None,
    ) -> bool:
        """
        Checks whether `user_email` is authorized to access `event_id`
        either as the owner or as an added collaborator.
        """
        if not event_id or not user_email:
            return False

        clean_user = user_email.strip().lower()
        if owner_organizer_id and clean_user == owner_organizer_id.strip().lower():
            return True

        collab = self.repository.get_by_event_and_email(event_id.strip(), clean_user)
        return collab is not None

    def remove_collaborator(
        self,
        event_id: str,
        owner_organizer_id: str,
        collaborator_email: str,
    ) -> bool:
        """
        Removes a collaborator from an event after verifying that `owner_organizer_id`
        matches the owner who shared the event.
        """
        existing = self.repository.get_by_event_and_email(event_id, collaborator_email)
        if existing is None:
            raise CollaborationNotFoundError("השותף המבוקש לא נמצא באירוע זה.")

        if existing.owner_organizer_id.lower() != owner_organizer_id.strip().lower():
            raise CollaborationPermissionError("רק בעל האירוע הראשי רשאי להסיר שותפים מהאירוע.")

        return self.repository.remove_collaborator(event_id, collaborator_email)


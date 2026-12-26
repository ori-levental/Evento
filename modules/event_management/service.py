"""
Business logic service for the standalone Core Event Management module (Epic 2).
Supports creating, viewing, editing, and deleting multiple events per organizer.
Zero dependencies on other project modules.
"""

import uuid
from datetime import date, datetime
from typing import List, Optional, Union

from .models import Event
from .repository import EventRepository
from .validators import EventValidationError, validate_event_data


class EventNotFoundError(Exception):
    """Raised when a requested event does not exist."""


class EventPermissionError(Exception):
    """Raised when an organizer attempts to access or modify another organizer's event."""


class EventManagementService:
    """
    Standalone service for Core Event Management (Epic 2).
    Completely decoupled from other Evento modules.
    """

    def __init__(self, repository: Optional[EventRepository] = None) -> None:
        self.repository = repository or EventRepository()

    def create_event(
        self,
        organizer_id: str,
        name: str,
        event_type: str,
        event_date: Union[date, str],
        expected_attendees: int,
    ) -> Event:
        """
        Creates a new event for the given organizer after validating all fields.
        """
        parsed_date = validate_event_data(
            organizer_id=organizer_id,
            name=name,
            event_type=event_type,
            event_date=event_date,
            expected_attendees=expected_attendees,
        )

        now = datetime.utcnow()
        event = Event(
            event_id=str(uuid.uuid4()),
            organizer_id=organizer_id.strip(),
            name=name.strip(),
            event_type=event_type.strip(),
            event_date=parsed_date,
            expected_attendees=expected_attendees,
            created_at=now,
            updated_at=now,
        )
        return self.repository.save_event(event)

    def get_event(self, event_id: str, organizer_id: Optional[str] = None) -> Event:
        """
        Retrieves an event by ID. If organizer_id is provided, verifies ownership.
        """
        event = self.repository.get_by_id(event_id)
        if event is None:
            raise EventNotFoundError("האירוע המבוקש לא נמצא.")

        if organizer_id is not None and event.organizer_id != organizer_id.strip():
            raise EventPermissionError("אין לך הרשאה לצפות באירוע זה.")

        return event

    def list_organizer_events(self, organizer_id: str) -> List[Event]:
        """
        Returns all events belonging to the specified organizer, ordered by event date.
        """
        if not organizer_id or not organizer_id.strip():
            raise EventValidationError(["מזהה מארגן (organizer_id) הוא שדה חובה."])
        return self.repository.list_by_organizer(organizer_id)

    def update_event(
        self,
        event_id: str,
        organizer_id: str,
        name: Optional[str] = None,
        event_type: Optional[str] = None,
        event_date: Optional[Union[date, str]] = None,
        expected_attendees: Optional[int] = None,
    ) -> Event:
        """
        Updates an existing event's details after verifying ownership and validating fields.
        """
        event = self.get_event(event_id=event_id, organizer_id=organizer_id)

        updated_name = name if name is not None else event.name
        updated_type = event_type if event_type is not None else event.event_type
        updated_date_raw = event_date if event_date is not None else event.event_date
        updated_attendees = (
            expected_attendees if expected_attendees is not None else event.expected_attendees
        )

        parsed_date = validate_event_data(
            organizer_id=organizer_id,
            name=updated_name,
            event_type=updated_type,
            event_date=updated_date_raw,
            expected_attendees=updated_attendees,
        )

        event.name = updated_name.strip()
        event.event_type = updated_type.strip()
        event.event_date = parsed_date
        event.expected_attendees = updated_attendees
        event.updated_at = datetime.utcnow()

        return self.repository.save_event(event)

    def update_public_rsvp_settings(
        self,
        event_id: str,
        organizer_id: str,
        max_guests: Optional[object] = None,
    ) -> Event:
        """
        Configures the open public registration link for an event (max guests per registrant).
        Ensures the event has a valid public_rsvp_token.
        """
        event = self.get_event(event_id=event_id, organizer_id=organizer_id)
        if max_guests in (None, ""):
            parsed_max: Optional[int] = None
        else:
            try:
                parsed_max = int(max_guests)  # type: ignore[arg-type]
            except (ValueError, TypeError):
                raise EventValidationError(["מקסימום הנפשות לנרשם חייב להיות מספר שלם חיובי או ריק (ללא הגבלה)."])
            if parsed_max < 1:
                raise EventValidationError(["מקסימום הנפשות לנרשם חייב להיות לפחות 1 (או ריק ללא הגבלה)."])

        if not event.public_rsvp_token:
            event.public_rsvp_token = uuid.uuid4().hex[:16]
        event.public_rsvp_max_guests = parsed_max
        event.updated_at = datetime.utcnow()
        return self.repository.save_event(event)

    def get_by_public_rsvp_token(self, token: str) -> Event:
        """Public lookup by shareable registration token (no auth required)."""
        event = self.repository.get_by_public_rsvp_token(token)
        if event is None:
            raise EventNotFoundError("קישור ההרשמה אינו תקף או שהאירוע לא נמצא.")
        return event

    def delete_event(self, event_id: str, organizer_id: str) -> bool:
        """
        Deletes an event after verifying ownership, without affecting any other events.
        """
        self.get_event(event_id=event_id, organizer_id=organizer_id)
        return self.repository.delete_event(event_id)


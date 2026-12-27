"""
JSON API handler for the Core Event Management module (Epic 2).
Invoked exclusively via the authenticated Evento API Gateway (`gateway/server.py`).
"""

import os
import sys
from http import HTTPStatus
from typing import Any, Dict, Optional, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from modules.event_management.models import Event
from modules.event_management.repository import EventRepository, SQLiteEventRepository
from modules.event_management.service import (
    EventManagementService,
    EventNotFoundError,
    EventPermissionError,
)
from modules.event_management.validators import EventValidationError


def serialize_event(event: Event) -> Dict[str, Any]:
    return {
        "event_id": event.event_id,
        "organizer_id": event.organizer_id,
        "name": event.name,
        "event_type": event.event_type,
        "event_date": event.event_date.isoformat(),
        "expected_attendees": event.expected_attendees,
        "public_rsvp_token": event.public_rsvp_token,
        "public_rsvp_max_guests": event.public_rsvp_max_guests,
        "created_at": event.created_at.isoformat(),
        "updated_at": event.updated_at.isoformat(),
    }


class EventManagementAppContext:
    """Holds the isolated service and repository for the Event Management web server."""

    def __init__(self, repository: Optional[EventRepository] = None) -> None:
        self.repository = repository or SQLiteEventRepository("evento_events.db")
        self.service = EventManagementService(repository=self.repository)


def handle_api_request(
    ctx: EventManagementAppContext,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    body: Dict[str, Any],
) -> Tuple[int, Dict[str, Any]]:
    """
    Pure routing function for /api/events/* endpoints.
    Returns (http_status_code, response_dict).
    """
    try:
        if method == "GET" and path == "/api/events":
            organizer_id = query_params.get("organizer_id", "")
            events = ctx.service.list_organizer_events(organizer_id)
            return HTTPStatus.OK, {
                "ok": True,
                "events": [serialize_event(ev) for ev in events],
            }

        if method == "GET" and path == "/api/events/detail":
            event_id = query_params.get("event_id", "")
            organizer_id = query_params.get("organizer_id", "")
            event = ctx.service.get_event(event_id=event_id, organizer_id=organizer_id)
            if not event.public_rsvp_token:
                event = ctx.service.update_public_rsvp_settings(
                    event_id=event.event_id,
                    organizer_id=event.organizer_id,
                    max_guests=event.public_rsvp_max_guests,
                )
            return HTTPStatus.OK, {
                "ok": True,
                "event": serialize_event(event),
            }

        if method == "POST" and path == "/api/events/create":
            raw_attendees = body.get("expected_attendees", 0)
            try:
                attendees_int = int(raw_attendees)
            except (ValueError, TypeError):
                attendees_int = 0

            event = ctx.service.create_event(
                organizer_id=body.get("organizer_id", ""),
                name=body.get("name", ""),
                event_type=body.get("event_type", ""),
                event_date=body.get("event_date", ""),
                expected_attendees=attendees_int,
            )
            return HTTPStatus.CREATED, {
                "ok": True,
                "message": "האירוע נוצר בהצלחה!",
                "event": serialize_event(event),
            }

        if method == "POST" and path == "/api/events/update":
            raw_attendees = body.get("expected_attendees")
            updated_attendees: Optional[int] = None
            if raw_attendees is not None and str(raw_attendees).strip() != "":
                try:
                    updated_attendees = int(raw_attendees)
                except (ValueError, TypeError):
                    updated_attendees = 0

            event = ctx.service.update_event(
                event_id=body.get("event_id", ""),
                organizer_id=body.get("organizer_id", ""),
                name=body.get("name"),
                event_type=body.get("event_type"),
                event_date=body.get("event_date"),
                expected_attendees=updated_attendees,
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "פרטי האירוע עודכנו בהצלחה!",
                "event": serialize_event(event),
            }

        if method == "POST" and path == "/api/events/public-rsvp":
            event = ctx.service.update_public_rsvp_settings(
                event_id=body.get("event_id", ""),
                organizer_id=body.get("organizer_id", ""),
                max_guests=body.get("public_rsvp_max_guests"),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "הגדרות קישור ההרשמה הכללי עודכנו בהצלחה!",
                "event": serialize_event(event),
            }

        if method == "POST" and path == "/api/events/delete":
            ctx.service.delete_event(
                event_id=body.get("event_id", ""),
                organizer_id=body.get("organizer_id", ""),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "האירוע נמחק בהצלחה.",
            }

        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}

    except EventValidationError as exc:
        return HTTPStatus.BAD_REQUEST, {
            "ok": False,
            "error": "; ".join(exc.errors),
            "errors": exc.errors,
        }
    except EventNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, {
            "ok": False,
            "error": str(exc),
        }
    except EventPermissionError as exc:
        return HTTPStatus.FORBIDDEN, {
            "ok": False,
            "error": str(exc),
        }


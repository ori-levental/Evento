"""
JSON API handler for the Event Collaboration module (Epic 10).
Invoked exclusively via the authenticated Evento API Gateway (`gateway/server.py`).
"""

import os
import sys
from http import HTTPStatus
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from modules.event_collaboration.models import EventCollaborator
from modules.event_collaboration.repository import (
    CollaborationRepository,
    SQLiteCollaborationRepository,
)
from modules.event_collaboration.service import (
    CollaborationNotFoundError,
    CollaborationPermissionError,
    DuplicateCollaboratorError,
    EventCollaborationService,
)
from modules.event_collaboration.validators import CollaborationValidationError


def serialize_collaborator(record: EventCollaborator) -> Dict[str, Any]:
    return {
        "collaboration_id": record.collaboration_id,
        "event_id": record.event_id,
        "owner_organizer_id": record.owner_organizer_id,
        "collaborator_email": record.collaborator_email,
        "role": record.role,
        "created_at": record.created_at.isoformat(),
    }


class EventCollaborationAppContext:
    """Holds the isolated service, repository, and dev email outbox for Event Collaboration."""

    def __init__(self, repository: Optional[CollaborationRepository] = None) -> None:
        self.sent_emails: List[Dict[str, str]] = []

        def email_sender(to_email: str, subject: str, body: str) -> None:
            print(f"\n[COLLAB EMAIL -> {to_email}]\nSubject: {subject}\n{body}\n")
            self.sent_emails.append({"to": to_email, "subject": subject, "body": body})

        self.repository = repository or SQLiteCollaborationRepository("evento_collaboration.db")
        self.service = EventCollaborationService(
            repository=self.repository,
            email_sender=email_sender,
        )


def handle_api_request(
    ctx: EventCollaborationAppContext,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    body: Dict[str, Any],
) -> Tuple[int, Dict[str, Any]]:
    try:
        if method == "GET" and path == "/api/collaboration/list":
            event_id = query_params.get("event_id", "")
            collabs = ctx.service.list_event_collaborators(event_id)
            return HTTPStatus.OK, {
                "ok": True,
                "collaborators": [serialize_collaborator(c) for c in collabs],
            }

        if method == "GET" and path == "/api/collaboration/shared-with-me":
            email = query_params.get("email", "")
            shared = ctx.service.list_shared_events_for_organizer(email)
            return HTTPStatus.OK, {
                "ok": True,
                "shared_events": [serialize_collaborator(c) for c in shared],
            }

        if method == "POST" and path == "/api/collaboration/add":
            record = ctx.service.add_collaborator(
                event_id=body.get("event_id", ""),
                owner_organizer_id=body.get("owner_organizer_id", ""),
                collaborator_email=body.get("collaborator_email", ""),
                role=body.get("role", "co_organizer"),
            )
            return HTTPStatus.CREATED, {
                "ok": True,
                "message": "המארגן השותף נוסף בהצלחה ונשלחה אליו הודעת מייל!",
                "collaborator": serialize_collaborator(record),
            }

        if method == "POST" and path == "/api/collaboration/remove":
            ctx.service.remove_collaborator(
                event_id=body.get("event_id", ""),
                owner_organizer_id=body.get("owner_organizer_id", ""),
                collaborator_email=body.get("collaborator_email", ""),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "השותף הוסר מהאירוע בהצלחה.",
            }

        if method == "GET" and path == "/api/collaboration/dev-emails":
            return HTTPStatus.OK, {
                "ok": True,
                "emails": list(reversed(ctx.sent_emails[-10:])),
            }

        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}

    except CollaborationValidationError as exc:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "; ".join(exc.errors)}
    except DuplicateCollaboratorError as exc:
        return HTTPStatus.CONFLICT, {"ok": False, "error": str(exc)}
    except CollaborationNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": str(exc)}
    except CollaborationPermissionError as exc:
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": str(exc)}


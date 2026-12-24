"""
JSON API for Guest Management (/api/guests/*) and Public RSVP Portal (/api/rsvp/*).
"""

import base64
import os
import sys
from http import HTTPStatus
from typing import Any, Dict, Optional, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from modules.guest_management.models import Guest
from modules.guest_management.repository import GuestRepository, SQLiteGuestRepository
from modules.guest_management.service import (
    AccessChecker,
    GuestManagementService,
    GuestNotFoundError,
    GuestPermissionError,
)
from modules.guest_management.validators import GuestValidationError


def serialize_guest(g: Guest) -> Dict[str, Any]:
    return {
        "guest_id": g.guest_id,
        "event_id": g.event_id,
        "created_by": g.created_by,
        "name": g.name,
        "email": g.email,
        "phone": g.phone,
        "rsvp_status": g.rsvp_status,
        "plus_ones": g.plus_ones,
        "headcount": g.headcount,
        "max_guests": g.max_guests,
        "attending_count": g.attending_count,
        "declined_count": g.declined_count,
        "maybe_count": g.maybe_count,
        "unanswered_count": g.unanswered_count,
        "dietary_notes": g.dietary_notes,
        "rsvp_token": g.rsvp_token,
        "created_at": g.created_at.isoformat(),
        "updated_at": g.updated_at.isoformat(),
    }


class GuestManagementAppContext:
    def __init__(
        self,
        repository: Optional[GuestRepository] = None,
        access_checker: Optional[AccessChecker] = None,
    ) -> None:
        self.repository = repository or SQLiteGuestRepository("evento_guests.db")
        self.service = GuestManagementService(self.repository, access_checker)


_FIELDS = (
    "name",
    "email",
    "phone",
    "rsvp_status",
    "plus_ones",
    "dietary_notes",
    "max_guests",
    "attending_count",
    "declined_count",
    "maybe_count",
)


def handle_api_request(
    ctx: GuestManagementAppContext,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    body: Dict[str, Any],
    user_id: str = "",
) -> Tuple[int, Dict[str, Any]]:
    try:
        # Public RSVP Portal endpoints (no authentication required)
        if method == "GET" and path == "/api/rsvp":
            guest = ctx.service.get_public_rsvp(query_params.get("token", ""))
            return HTTPStatus.OK, {"ok": True, "guest": serialize_guest(guest)}

        if method == "POST" and path == "/api/rsvp/respond":
            guest = ctx.service.submit_public_rsvp(
                rsvp_token=body.get("token", ""),
                rsvp_status=body.get("rsvp_status", ""),
                plus_ones=body.get("plus_ones", 0),
                dietary_notes=body.get("dietary_notes", ""),
                attending_count=body.get("attending_count"),
                declined_count=body.get("declined_count"),
                maybe_count=body.get("maybe_count"),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "אישור ההגעה שלך נקלט בהצלחה! תודה.",
                "guest": serialize_guest(guest),
            }

        # Authenticated Organizer Guest List endpoints
        if method == "GET" and path == "/api/guests":
            guests = ctx.service.list_guests(
                event_id=query_params.get("event_id", ""),
                user_id=user_id,
                rsvp_status=query_params.get("status") or None,
                search=query_params.get("q") or None,
            )
            return HTTPStatus.OK, {
                "ok": True,
                "guests": [serialize_guest(g) for g in guests],
                "summary": ctx.service.summary(guests),
            }

        if method == "POST" and path == "/api/guests/create":
            guest = ctx.service.add_guest(
                event_id=body.get("event_id", ""),
                user_id=user_id,
                **{k: body.get(k) for k in _FIELDS if k in body},
            )
            return HTTPStatus.CREATED, {
                "ok": True,
                "message": "המוזמן נוסף בהצלחה!",
                "guest": serialize_guest(guest),
            }

        if method == "POST" and path == "/api/guests/update":
            guest = ctx.service.update_guest(
                guest_id=body.get("guest_id", ""),
                user_id=user_id,
                **{k: body.get(k) for k in _FIELDS if k in body},
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "פרטי המוזמן עודכנו.",
                "guest": serialize_guest(guest),
            }

        if method == "POST" and path == "/api/guests/import":
            b64_content = str(body.get("content_base64") or "").strip()
            if not b64_content:
                raise GuestValidationError(["לא התקבל תוכן קובץ לייבוא."])
            try:
                raw_bytes = base64.b64decode(b64_content)
            except Exception:
                raise GuestValidationError(["תוכן הקובץ שהועלה אינו מקודד באופן תקין."])
            result = ctx.service.import_guests(
                event_id=body.get("event_id", ""),
                user_id=user_id,
                filename=str(body.get("filename") or ""),
                raw_bytes=raw_bytes,
            )
            msg = f"יובאו {result['imported_count']} מוזמנים בהצלחה."
            if result["skipped_count"] > 0:
                msg += f" ({result['skipped_count']} שורות דולגו)"
            return HTTPStatus.OK, {
                "ok": True,
                "message": msg,
                "imported_count": result["imported_count"],
                "skipped_count": result["skipped_count"],
                "errors": result["errors"],
                "guests": [serialize_guest(g) for g in result["guests"]],
            }

        if method == "POST" and path == "/api/guests/delete":
            ctx.service.delete_guest(guest_id=body.get("guest_id", ""), user_id=user_id)
            return HTTPStatus.OK, {"ok": True, "message": "המוזמן הוסר מהרשימה."}

        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}

    except GuestValidationError as exc:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "; ".join(exc.errors), "errors": exc.errors}
    except GuestNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": str(exc)}
    except GuestPermissionError as exc:
        status = HTTPStatus.UNAUTHORIZED if not user_id else HTTPStatus.FORBIDDEN
        return status, {"ok": False, "error": str(exc)}

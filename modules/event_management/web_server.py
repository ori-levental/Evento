"""
Standalone HTTP Server & JSON API for the Core Event Management module (Epic 2).
Uses only Python's standard library (http.server, json, os) for zero external dependencies.
Serves both the REST API (/api/events/*) and the Event Management Frontend UI.
"""

import json
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

# Allow running this file directly via the IDE 'Run' button
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from modules.event_management.models import Event
from modules.event_management.repository import EventRepository, SQLiteEventRepository
from modules.event_management.service import (
    EventManagementService,
    EventNotFoundError,
    EventPermissionError,
)
from modules.event_management.validators import EventValidationError

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")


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
            attendees_int = None
            if raw_attendees is not None and str(raw_attendees).strip() != "":
                try:
                    attendees_int = int(raw_attendees)
                except (ValueError, TypeError):
                    attendees_int = 0

            event = ctx.service.update_event(
                event_id=body.get("event_id", ""),
                organizer_id=body.get("organizer_id", ""),
                name=body.get("name"),
                event_type=body.get("event_type"),
                event_date=body.get("event_date"),
                expected_attendees=attendees_int,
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


def create_request_handler(ctx: EventManagementAppContext):
    class EventManagementHTTPRequestHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _serve_static(self, rel_path: str, content_type: str) -> None:
            full_path = os.path.join(FRONTEND_DIR, rel_path)
            if not os.path.isfile(full_path):
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return
            with open(full_path, "rb") as f:
                content = f.read()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            raw_qs = parse_qs(parsed.query)
            query_params = {k: v[0] for k, v in raw_qs.items() if v}

            if path.startswith("/api/"):
                status, payload = handle_api_request(ctx, "GET", path, query_params, {})
                self._send_json(status, payload)
                return

            if path in ("/", "/index.html"):
                self._serve_static("index.html", "text/html; charset=utf-8")
            elif path == "/styles.css":
                self._serve_static("styles.css", "text/css; charset=utf-8")
            elif path == "/app.js":
                self._serve_static("app.js", "application/javascript; charset=utf-8")
            else:
                self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                body = json.loads(raw_body) if raw_body else {}
            except json.JSONDecodeError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON לא תקין."})
                return

            status, payload = handle_api_request(ctx, "POST", parsed.path, {}, body)
            self._send_json(status, payload)

        def log_message(self, format: str, *args: Any) -> None:
            pass

    return EventManagementHTTPRequestHandler


def run_server(host: str = "127.0.0.1", port: int = 8001) -> None:
    ctx = EventManagementAppContext()
    handler_cls = create_request_handler(ctx)
    server = HTTPServer((host, port), handler_cls)
    print(f"Evento - Core Event Management Server running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run_server()


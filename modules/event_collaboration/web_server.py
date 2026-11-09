"""
Standalone HTTP Server & JSON API for the Event Collaboration module (Epic 10).
Uses only Python's standard library (http.server, json, os) for zero external dependencies.
Serves both the REST API (/api/collaboration/*) and the Event Collaboration Frontend UI.
"""

import json
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

# Allow running this file directly via the IDE 'Run' button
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

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")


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


def create_request_handler(ctx: EventCollaborationAppContext):
    class EventCollaborationHTTPRequestHandler(BaseHTTPRequestHandler):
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

    return EventCollaborationHTTPRequestHandler


def run_server(host: str = "127.0.0.1", port: int = 8002) -> None:
    ctx = EventCollaborationAppContext()
    handler_cls = create_request_handler(ctx)
    server = HTTPServer((host, port), handler_cls)
    print(f"Evento - Event Collaboration Server running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run_server()


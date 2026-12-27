"""
Standalone HTTP Server & JSON API for the unified Evento Frontend:
- Module 1: User Accounts (Epic 1 -> /api/auth/*)
- Module 2: Core Event Management (Epic 2 -> /api/events/*)
- Module 3: Event Collaboration (Epic 10 -> /api/collaboration/*)

Each backend module remains 100% isolated in its own package and SQLite database,
while this HTTP server routes requests to the respective module handler and serves the unified SPA frontend.
"""

import gzip
import json
import os
import smtplib
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from email.message import EmailMessage
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

# Allow running this file directly via the IDE 'Run' button
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.ai_assistant.repository import AIRepository, SQLiteAIRepository
from modules.ai_assistant.web_server import (
    AIAssistantAppContext,
    handle_api_request as handle_ai_api_request,
)
from modules.guest_management.repository import GuestRepository, SQLiteGuestRepository
from modules.guest_management.web_server import (
    GuestManagementAppContext,
    handle_api_request as handle_guests_api_request,
)
from modules.supabase_db import (
    SupabaseAIRepository,
    SupabaseCollaborationRepository,
    SupabaseEventRepository,
    SupabaseGuestRepository,
    SupabaseRestClient,
    SupabaseTaskRepository,
    SupabaseUserRepository,
    SupabaseVendorRepository,
    is_supabase_configured,
)
from modules.supabase_db.client import SupabaseError
from modules.task_management.repository import SQLiteTaskRepository, TaskRepository
from modules.task_management.web_server import (
    TaskManagementAppContext,
    handle_api_request as handle_tasks_api_request,
)
from modules.event_collaboration.repository import (
    CollaborationRepository,
    SQLiteCollaborationRepository,
)
from modules.event_collaboration.service import EventCollaborationService
from modules.event_collaboration.web_server import (
    EventCollaborationAppContext,
    handle_api_request as handle_collaboration_api_request,
)
from modules.event_management.repository import EventRepository, SQLiteEventRepository
from modules.event_management.web_server import (
    EventManagementAppContext,
    handle_api_request as handle_events_api_request,
    serialize_event,
)
from modules.user_accounts.credential_change import CredentialChangeService
from modules.user_accounts.models import User
from modules.user_accounts.repository import SQLiteUserRepository, UserRepository
from modules.user_accounts.service import AuthenticationError, DuplicateUserError, UserAccountService
from modules.user_accounts.validators import ValidationError
from modules.vendor_management.repository import SQLiteVendorRepository, VendorRepository
from modules.vendor_management.web_server import (
    VendorManagementAppContext,
    handle_api_request as handle_vendors_api_request,
)

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")
ENV_FILE_PATH = os.path.join(PROJECT_ROOT, ".env")
# Directory for the SQLite files. Docker mounts a volume here so data survives restarts.
DATA_DIR = os.environ.get("EVENTO_DATA_DIR", "")


def data_path(filename: str) -> str:
    """Returns the SQLite file path inside EVENTO_DATA_DIR (or the working directory)."""
    if not DATA_DIR:
        return filename
    os.makedirs(DATA_DIR, exist_ok=True)
    return os.path.join(DATA_DIR, filename)


_DOTENV_LOCK = threading.Lock()
_DOTENV_CACHE_SIG: Optional[Tuple[float, int]] = None


def load_dotenv_if_present() -> None:
    """Loads key=value pairs from .env in the project root, cached by file mtime+size."""
    global _DOTENV_CACHE_SIG
    try:
        st = os.stat(ENV_FILE_PATH)
    except OSError:
        return
    sig = (st.st_mtime, st.st_size)
    if _DOTENV_CACHE_SIG == sig:
        return
    with _DOTENV_LOCK:
        if _DOTENV_CACHE_SIG == sig:
            return
        with open(ENV_FILE_PATH, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                k = key.strip()
                v = val.strip().strip('"').strip("'")
                if v and not os.environ.get(k, "").strip():
                    os.environ[k] = v
        _DOTENV_CACHE_SIG = sig


def send_real_smtp_email_if_configured(to_email: str, subject: str, body: str) -> bool:
    """
    Sends a real email via SMTP (default: Gmail TLS on port 587) if EVENTO_SMTP_EMAIL
    and EVENTO_SMTP_PASSWORD are configured in environment variables or .env.
    Returns True if sent via real SMTP, False otherwise.
    """
    load_dotenv_if_present()
    smtp_user = os.environ.get("EVENTO_SMTP_EMAIL", "").strip()
    smtp_pass = os.environ.get("EVENTO_SMTP_PASSWORD", "").strip()
    smtp_host = os.environ.get("EVENTO_SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.environ.get("EVENTO_SMTP_PORT", "587"))

    if not smtp_user or not smtp_pass:
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"Evento <{smtp_user}>"
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
        server.starttls(context=ssl.create_default_context())
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
    return True


def serialize_user(user: User) -> Dict[str, Any]:
    return {
        "user_id": user.user_id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "created_at": user.created_at.isoformat(),
    }


class UserAccountsAppContext:
    """
    Holds the isolated services for User Accounts (Epic 1), Event Management (Epic 2),
    and Event Collaboration (Epic 10), plus a shared dev email outbox for the UI panel.
    """

    def __init__(
        self,
        repository: Optional[UserRepository] = None,
        event_repository: Optional[EventRepository] = None,
        collaboration_repository: Optional[CollaborationRepository] = None,
        vendor_repository: Optional[VendorRepository] = None,
        ai_repository: Optional[AIRepository] = None,
        guest_repository: Optional[GuestRepository] = None,
        task_repository: Optional[TaskRepository] = None,
        supabase_client: Optional[SupabaseRestClient] = None,
    ) -> None:
        self.sent_emails: List[Dict[str, str]] = []
        load_dotenv_if_present()

        # If caller explicitly injected in-memory repositories (unit/API tests) without
        # passing a supabase_client, stay strictly offline and never hit live Supabase.
        in_test_override = supabase_client is None and any(
            r is not None
            for r in (
                repository,
                event_repository,
                collaboration_repository,
                vendor_repository,
                ai_repository,
                guest_repository,
                task_repository,
            )
        )
        use_supabase = supabase_client is not None or (not in_test_override and is_supabase_configured())
        sb_client = supabase_client if supabase_client is not None else (SupabaseRestClient() if use_supabase else None)
        self.db_backend = "Supabase Cloud" if sb_client is not None else "Local SQLite"
        self._auth_cache_lock = threading.Lock()
        self._auth_cache: Dict[str, Tuple[User, float]] = {}
        self._auth_cache_ttl = 5.0
        self._access_cache_lock = threading.Lock()
        self._access_cache: Dict[Tuple[str, str], Tuple[Optional[str], float]] = {}
        self._access_cache_ttl = 5.0
        self._io_pool: Optional[ThreadPoolExecutor] = (
            ThreadPoolExecutor(max_workers=4) if sb_client is not None else None
        )

        def email_sender(to_email: str, subject: str, body: str) -> None:
            sent_via_smtp = False
            try:
                sent_via_smtp = send_real_smtp_email_if_configured(to_email, subject, body)
            except Exception as smtp_err:
                print(f"[SMTP ERROR -> {to_email}] {smtp_err}")

            mode_label = "REAL SMTP EMAIL SENT" if sent_via_smtp else "EMAIL SENT (LOCAL OUTBOX)"
            print(f"\n[{mode_label} -> {to_email}]\nSubject: {subject}\n{body}\n")
            self.sent_emails.append(
                {
                    "to": to_email,
                    "subject": subject,
                    "body": body,
                }
            )

        # Module 1: User Accounts (isolated repository & services)
        self.repository = repository or (
            SupabaseUserRepository(sb_client) if sb_client is not None else SQLiteUserRepository(data_path("evento_users.db"))
        )
        self.account_service = UserAccountService(
            repository=self.repository,
            email_sender=email_sender,
        )
        self.credential_service = CredentialChangeService(
            repository=self.repository,
            email_sender=email_sender,
        )

        # Module 2: Core Event Management (isolated repository & service)
        self.event_ctx = EventManagementAppContext(
            repository=event_repository or (
                SupabaseEventRepository(sb_client) if sb_client is not None else SQLiteEventRepository(data_path("evento_events.db"))
            )
        )

        # Module 3: Event Collaboration (isolated repository & service)
        collab_repo = collaboration_repository or (
            SupabaseCollaborationRepository(sb_client) if sb_client is not None else SQLiteCollaborationRepository(data_path("evento_collaboration.db"))
        )
        self.collab_ctx = EventCollaborationAppContext(repository=collab_repo)
        self.collab_ctx.sent_emails = self.sent_emails
        self.collab_ctx.service = EventCollaborationService(
            repository=collab_repo,
            email_sender=email_sender,
        )

        # Module 4: Vendor Management (isolated repository; access rules injected here)
        self.vendor_ctx = VendorManagementAppContext(
            repository=vendor_repository or (
                SupabaseVendorRepository(sb_client) if sb_client is not None else SQLiteVendorRepository(data_path("evento_vendors.db"))
            ),
            access_checker=self.event_access_level,
        )

        # Module 5: Context-Aware AI Planning Assistant (isolated repository; read-only context injected)
        self.ai_ctx = AIAssistantAppContext(
            repository=ai_repository or (
                SupabaseAIRepository(sb_client) if sb_client is not None else SQLiteAIRepository(data_path("evento_ai.db"))
            ),
            access_checker=self.event_access_level,
            context_provider=self.build_ai_event_context,
        )

        # Module 6: Guest Management & Public RSVP Portal (Epics #1 & #21)
        self.guest_ctx = GuestManagementAppContext(
            repository=guest_repository or (
                SupabaseGuestRepository(sb_client) if sb_client is not None else SQLiteGuestRepository(data_path("evento_guests.db"))
            ),
            access_checker=self.event_access_level,
        )

        # Module 7: Event Task Management (Epic #11)
        self.task_ctx = TaskManagementAppContext(
            repository=task_repository or (
                SupabaseTaskRepository(sb_client) if sb_client is not None else SQLiteTaskRepository(data_path("evento_tasks.db"))
            ),
            access_checker=self.event_access_level,
        )

    def get_cached_authenticated_user(self, token: str) -> User:
        """
        Resolves the authenticated user with a short-lived (5s) in-memory cache
        to avoid redundant DB round-trips during parallel UI loads.
        Cache entries are immediately invalidated on logout or credential/profile mutations.
        """
        clean_token = (token or "").strip()
        if not clean_token:
            return self.account_service.get_authenticated_user(token)
        now = time.monotonic()
        with self._auth_cache_lock:
            cached = self._auth_cache.get(clean_token)
            if cached is not None and cached[1] > now:
                return cached[0]
        user = self.account_service.get_authenticated_user(clean_token)
        with self._auth_cache_lock:
            self._auth_cache[clean_token] = (user, now + self._auth_cache_ttl)
        return user

    def invalidate_auth_cache(self, token: Optional[str] = None, user_id: Optional[str] = None) -> None:
        with self._auth_cache_lock:
            if token:
                self._auth_cache.pop(token.strip(), None)
            if user_id:
                stale = [t for t, (u, _) in self._auth_cache.items() if u.user_id == user_id]
                for t in stale:
                    self._auth_cache.pop(t, None)
            if not token and not user_id:
                self._auth_cache.clear()

    def build_ai_event_context(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Builds a read-only planning snapshot for the AI module without coupling modules."""
        event = self.event_ctx.repository.get_by_id(event_id)
        if event is None:
            return None
        if self._io_pool is not None:
            f_vendors = self._io_pool.submit(self.vendor_ctx.repository.list_by_event, event_id)
            f_collab = self._io_pool.submit(self.collab_ctx.repository.list_by_event, event_id)
            f_guests = self._io_pool.submit(self.guest_ctx.repository.list_by_event, event_id)
            f_tasks = self._io_pool.submit(self.task_ctx.repository.list_by_event, event_id)
            vendors = f_vendors.result()
            collaborators = f_collab.result()
            guests = f_guests.result()
            tasks = f_tasks.result()
        else:
            vendors = self.vendor_ctx.repository.list_by_event(event_id)
            collaborators = self.collab_ctx.repository.list_by_event(event_id)
            guests = self.guest_ctx.repository.list_by_event(event_id)
            tasks = self.task_ctx.repository.list_by_event(event_id)
        summary = self.vendor_ctx.service.summary(vendors)
        guest_summary = self.guest_ctx.service.summary(guests)
        task_summary = self.task_ctx.service.summary(tasks)
        return {
            "event_id": event.event_id,
            "name": event.name,
            "event_type": event.event_type,
            "event_date": event.event_date.isoformat() if hasattr(event.event_date, "isoformat") else str(event.event_date),
            "expected_attendees": event.expected_attendees,
            "vendor_count": summary["vendor_count"],
            "vendor_categories": sorted({v.category for v in vendors}),
            "total_quoted": summary["total_quoted"],
            "total_paid": summary["total_paid"],
            "balance_due": summary["balance_due"],
            "collaborator_count": len(collaborators),
            "guest_count": guest_summary["total_guests"],
            "confirmed_headcount": guest_summary["confirmed_headcount"],
            "pending_rsvp_count": guest_summary["pending"],
            "task_count": task_summary["total_tasks"],
            "completed_tasks": task_summary["done"],
            "open_tasks": task_summary["todo"] + task_summary["in_progress"],
        }

    def cascade_delete_event_data(self, event_id: str) -> None:
        """Removes all dependent module records (vendors, guests, tasks, collaborators, AI history) for a deleted event."""
        clean_id = (event_id or "").strip()
        if not clean_id:
            return
        self.vendor_ctx.repository.delete_by_event(clean_id)
        self.guest_ctx.repository.delete_by_event(clean_id)
        self.task_ctx.repository.delete_by_event(clean_id)
        self.collab_ctx.repository.delete_by_event(clean_id)
        self.ai_ctx.repository.clear_by_event(clean_id)
        self.invalidate_access_cache(event_id=clean_id)

    def cascade_delete_user_data(self, user_email: str) -> None:
        """Deletes all events owned by a deleted user (with cascading children) and removes shared collaborator links."""
        clean_email = (user_email or "").strip().lower()
        if not clean_email:
            return
        owned_events = self.event_ctx.repository.list_by_organizer(clean_email)
        for ev in owned_events:
            self.cascade_delete_event_data(ev.event_id)
            self.event_ctx.repository.delete_event(ev.event_id)
        self.collab_ctx.repository.delete_by_collaborator_email(clean_email)
        self.invalidate_access_cache()

    def sync_user_email_change(self, old_email: str, new_email: str) -> None:
        """Keeps event ownership and collaboration links in sync when a user changes their email address."""
        old_clean = (old_email or "").strip().lower()
        new_clean = (new_email or "").strip().lower()
        if not old_clean or not new_clean or old_clean == new_clean:
            return
        self.event_ctx.repository.reassign_organizer(old_clean, new_clean)
        self.collab_ctx.repository.update_email_references(old_clean, new_clean)
        self.invalidate_access_cache()

    def invalidate_access_cache(self, event_id: Optional[str] = None) -> None:
        with self._access_cache_lock:
            if event_id:
                clean_id = event_id.strip()
                stale = [k for k in self._access_cache if k[0] == clean_id]
                for k in stale:
                    self._access_cache.pop(k, None)
            else:
                self._access_cache.clear()

    def event_access_level(self, event_id: str, user_email: str) -> Optional[str]:
        """
        Returns "edit" for the event owner or a co-organizer, "view" for a viewer,
        or None when the user has no access to the event.
        Uses a short-lived (5s) cache invalidated immediately on event/collaborator mutations.
        """
        clean_id = (event_id or "").strip()
        email = (user_email or "").strip().lower()
        cache_key = (clean_id, email)
        now = time.monotonic()
        with self._access_cache_lock:
            cached = self._access_cache.get(cache_key)
            if cached is not None and cached[1] > now:
                return cached[0]

        event = self.event_ctx.repository.get_by_id(clean_id)
        if event is None:
            level: Optional[str] = None
        elif event.organizer_id.strip().lower() == email:
            level = "edit"
        else:
            collab = self.collab_ctx.repository.get_by_event_and_email(clean_id, email)
            if collab is None:
                level = None
            else:
                level = "edit" if collab.role == "co_organizer" else "view"

        with self._access_cache_lock:
            self._access_cache[cache_key] = (level, now + self._access_cache_ttl)
        return level


MAX_REQUEST_BODY_BYTES = 4 * 1024 * 1024  # 4 MB hard cap on JSON POST bodies


def _sanitize_public_guest(guest_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Strip internal IDs and organizer PII (created_by, event_id) from public RSVP responses."""
    sanitized = dict(guest_dict)
    sanitized.pop("created_by", None)
    sanitized.pop("event_id", None)
    return sanitized


def is_dev_outbox_enabled() -> bool:
    """
    Controls whether the in-memory developer email outbox (/api/auth/dev-emails and
    latest_email response fields) is exposed. Disabled by default (Secure by Default);
    set EVENTO_DEV_OUTBOX=true in local dev/CI test environments only.
    """
    return os.environ.get("EVENTO_DEV_OUTBOX", "false").strip().lower() in (
        "1", "true", "yes", "on"
    )


def handle_api_request(
    ctx: UserAccountsAppContext,
    method: str,
    path: str,
    body: Dict[str, Any],
    auth_token: Optional[str] = None,
    query_params: Optional[Dict[str, Any]] = None,
) -> Tuple[int, Dict[str, Any]]:
    """
    Pure routing function for /api/auth/*, /api/events/*, and /api/collaboration/* endpoints.
    Each prefix delegates strictly to its own isolated backend module.
    """
    token = auth_token or body.get("session_token", "")
    path = path.rstrip("/") if path != "/" else path
    q_params = dict(query_params or {})

    # Delegate /api/events/* to Module 2 (Event Management) – strictly authenticated
    if path.startswith("/api/events"):
        if not token:
            return HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "נדרשת התחברות למערכת."}
        try:
            auth_user = ctx.get_cached_authenticated_user(token)
        except AuthenticationError as exc:
            return HTTPStatus.UNAUTHORIZED, {"ok": False, "error": str(exc)}

        # Always bind organizer_id to the verified authenticated user (never trust client-supplied identity)
        q_params["organizer_id"] = auth_user.email
        body = dict(body)
        body["organizer_id"] = auth_user.email

        # Allow verified collaborators to view or (if co_organizer) edit a shared event via the unified gateway
        req_event_id = q_params.get("event_id") or body.get("event_id")
        req_organizer = auth_user.email.strip().lower()
        detail_access_level = "owner"
        if req_event_id:
            ev_obj = ctx.event_ctx.repository.get_by_id(req_event_id)
            if ev_obj is not None and ev_obj.organizer_id.lower() != req_organizer:
                collab_rec = ctx.collab_ctx.repository.get_by_event_and_email(req_event_id, req_organizer)
                if collab_rec is not None:
                    detail_access_level = "co_organizer" if collab_rec.role == "co_organizer" else "viewer"
                    if path == "/api/events/detail" and method == "GET":
                        q_params = dict(q_params)
                        q_params["organizer_id"] = ev_obj.organizer_id
                    elif path in ("/api/events/update", "/api/events/public-rsvp") and method == "POST" and collab_rec.role == "co_organizer":
                        body = dict(body)
                        body["organizer_id"] = ev_obj.organizer_id

        status, ev_payload = handle_events_api_request(ctx.event_ctx, method, path, q_params, body)
        if path == "/api/events/detail" and method == "GET" and status == HTTPStatus.OK and "event" in ev_payload:
            ev_payload["access_level"] = detail_access_level
        if method == "POST" and path in ("/api/events/create", "/api/events/update", "/api/events/delete"):
            target_event_id = req_event_id or (ev_payload.get("event") or {}).get("event_id")
            if path == "/api/events/delete" and status == HTTPStatus.OK and target_event_id:
                ctx.cascade_delete_event_data(target_event_id)
            else:
                ctx.invalidate_access_cache(event_id=target_event_id)
        return status, ev_payload

    # Delegate /api/vendors/* to Module 4 (Vendor Management) – requires a logged-in user
    if path.startswith("/api/vendors"):
        user_email = ""
        if token:
            try:
                user_email = ctx.get_cached_authenticated_user(token).email
            except AuthenticationError:
                user_email = ""
        return handle_vendors_api_request(ctx.vendor_ctx, method, path, q_params, body, user_email)

    # Delegate /api/ai/* to Module 5 (Context-Aware AI Planning Assistant) – requires a logged-in user
    if path.startswith("/api/ai"):
        load_dotenv_if_present()
        user_email = ""
        if token:
            try:
                user_email = ctx.get_cached_authenticated_user(token).email
            except AuthenticationError:
                user_email = ""
        return handle_ai_api_request(ctx.ai_ctx, method, path, q_params, body, user_email)

    # Delegate /api/rsvp/open (Open Public Event Self-Registration – no login required)
    if path == "/api/rsvp/open":
        from modules.event_management.service import EventNotFoundError as _EvNotFound
        from modules.guest_management.validators import GuestValidationError as _GuestValErr
        from modules.guest_management.web_server import serialize_guest as _ser_guest
        try:
            if method == "GET":
                pub_token = str(q_params.get("token") or "").strip()
                ev_obj = ctx.event_ctx.service.get_by_public_rsvp_token(pub_token)
                return HTTPStatus.OK, {
                    "ok": True,
                    "event": {
                        "name": ev_obj.name,
                        "event_type": ev_obj.event_type,
                        "event_date": ev_obj.event_date.isoformat() if hasattr(ev_obj.event_date, "isoformat") else str(ev_obj.event_date),
                        "public_rsvp_max_guests": ev_obj.public_rsvp_max_guests,
                    },
                }
            if method == "POST":
                pub_token = str(body.get("token") or "").strip()
                ev_obj = ctx.event_ctx.service.get_by_public_rsvp_token(pub_token)
                guest = ctx.guest_ctx.service.register_public_guest(
                    event_id=ev_obj.event_id,
                    name=body.get("name", ""),
                    email=body.get("email", ""),
                    phone=body.get("phone", ""),
                    dietary_notes=body.get("dietary_notes", ""),
                    attending_count=body.get("attending_count", 1),
                    declined_count=body.get("declined_count", 0),
                    maybe_count=body.get("maybe_count", 0),
                    max_guests=ev_obj.public_rsvp_max_guests,
                )
                return HTTPStatus.CREATED, {
                    "ok": True,
                    "message": "נרשמת לאירוע בהצלחה! תודה רבה.",
                    "guest": _sanitize_public_guest(_ser_guest(guest)),
                    "event": {
                        "name": ev_obj.name,
                        "event_type": ev_obj.event_type,
                        "event_date": ev_obj.event_date.isoformat() if hasattr(ev_obj.event_date, "isoformat") else str(ev_obj.event_date),
                        "public_rsvp_max_guests": ev_obj.public_rsvp_max_guests,
                    },
                }
            return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}
        except _EvNotFound as exc:
            return HTTPStatus.NOT_FOUND, {"ok": False, "error": str(exc)}
        except _GuestValErr as exc:
            return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "; ".join(exc.errors), "errors": exc.errors}

    # Delegate /api/rsvp* (Public Guest RSVP Portal – no login required) and /api/guests* to Module 6
    if path.startswith("/api/rsvp"):
        status, rsvp_payload = handle_guests_api_request(ctx.guest_ctx, method, path, q_params, body, "")
        if status == HTTPStatus.OK and "guest" in rsvp_payload:
            ev_obj = ctx.event_ctx.repository.get_by_id(rsvp_payload["guest"]["event_id"])
            if ev_obj is not None:
                rsvp_payload["event"] = {
                    "name": ev_obj.name,
                    "event_type": ev_obj.event_type,
                    "event_date": ev_obj.event_date.isoformat() if hasattr(ev_obj.event_date, "isoformat") else str(ev_obj.event_date),
                }
            rsvp_payload["guest"] = _sanitize_public_guest(rsvp_payload["guest"])
        return status, rsvp_payload

    if path.startswith("/api/guests"):
        user_email = ""
        if token:
            try:
                user_email = ctx.get_cached_authenticated_user(token).email
            except AuthenticationError:
                user_email = ""
        return handle_guests_api_request(ctx.guest_ctx, method, path, q_params, body, user_email)

    # Delegate /api/tasks* to Module 7 (Event Task Management) – requires a logged-in user
    if path.startswith("/api/tasks"):
        user_email = ""
        if token:
            try:
                user_email = ctx.get_cached_authenticated_user(token).email
            except AuthenticationError:
                user_email = ""
        return handle_tasks_api_request(ctx.task_ctx, method, path, q_params, body, user_email)

    # Delegate /api/collaboration/* to Module 3 (Event Collaboration) – strictly authenticated & ownership-checked
    if path.startswith("/api/collaboration"):
        if path == "/api/collaboration/dev-emails":
            if not is_dev_outbox_enabled():
                return HTTPStatus.FORBIDDEN, {
                    "ok": False,
                    "error": "תיבת ההודעות למפתחים מושבתת בסביבה זו (EVENTO_DEV_OUTBOX=false).",
                }
            return handle_collaboration_api_request(ctx.collab_ctx, method, path, q_params, body)

        if not token:
            return HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "נדרשת התחברות למערכת."}
        try:
            auth_user = ctx.get_cached_authenticated_user(token)
        except AuthenticationError as exc:
            return HTTPStatus.UNAUTHORIZED, {"ok": False, "error": str(exc)}

        # Always bind identity fields to the verified authenticated user
        q_params["email"] = auth_user.email
        q_params["requester_email"] = auth_user.email
        body = dict(body)
        body["owner_organizer_id"] = auth_user.email

        # Enforce event ownership for mutating collaborator actions and event access for listing
        if method == "POST" and path in ("/api/collaboration/add", "/api/collaboration/remove"):
            target_ev_id = str(body.get("event_id") or "").strip()
            ev_obj = ctx.event_ctx.repository.get_by_id(target_ev_id) if target_ev_id else None
            if ev_obj is None or ev_obj.organizer_id.lower() != auth_user.email.lower():
                return HTTPStatus.FORBIDDEN, {"ok": False, "error": "רק בעל האירוע יכול לנהל שותפים לאירוע זה."}
        elif method == "GET" and path == "/api/collaboration/list":
            target_ev_id = str(q_params.get("event_id") or "").strip()
            if not target_ev_id or ctx.event_access_level(target_ev_id, auth_user.email) is None:
                return HTTPStatus.FORBIDDEN, {"ok": False, "error": "אין לך הרשאה לצפות בשותפים של אירוע זה."}

        status, collab_payload = handle_collaboration_api_request(
            ctx.collab_ctx, method, path, q_params, body
        )
        if method == "POST" and path in ("/api/collaboration/add", "/api/collaboration/remove"):
            ctx.invalidate_access_cache(event_id=body.get("event_id"))
        # Enrich shared-with-me response with event details for the unified frontend
        if (
            method == "GET"
            and path == "/api/collaboration/shared-with-me"
            and status == HTTPStatus.OK
            and "shared_events" in collab_payload
        ):
            items = collab_payload["shared_events"]
            if ctx._io_pool is not None and len(items) > 1:
                futures = [
                    (item, ctx._io_pool.submit(ctx.event_ctx.repository.get_by_id, item.get("event_id", "")))
                    for item in items
                ]
                for item, fut in futures:
                    ev_obj = fut.result()
                    if ev_obj is not None:
                        item["event"] = serialize_event(ev_obj)
            else:
                for item in items:
                    ev_obj = ctx.event_ctx.repository.get_by_id(item.get("event_id", ""))
                    if ev_obj is not None:
                        item["event"] = serialize_event(ev_obj)
        return status, collab_payload

    try:
        if method == "POST" and path == "/api/auth/register":
            user = ctx.account_service.register_user(
                first_name=body.get("first_name", ""),
                last_name=body.get("last_name", ""),
                email=body.get("email", ""),
                password=body.get("password", ""),
                confirm_password=body.get("confirm_password", ""),
            )
            return HTTPStatus.CREATED, {
                "ok": True,
                "message": "ההרשמה בוצעה בהצלחה! כעת ניתן להתחבר.",
                "user": serialize_user(user),
            }

        if method == "POST" and path == "/api/auth/login":
            user, session = ctx.account_service.login_with_session(
                email=body.get("email", ""),
                password=body.get("password", ""),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": f"ברוך הבא, {user.first_name} {user.last_name}!",
                "user": serialize_user(user),
                "session_token": session.session_token,
            }

        if method == "POST" and path == "/api/auth/logout":
            ctx.account_service.logout(token)
            ctx.invalidate_auth_cache(token=token)
            return HTTPStatus.OK, {
                "ok": True,
                "message": "התנתקת מהמערכת בהצלחה.",
            }

        if method == "GET" and path == "/api/auth/me":
            user = ctx.get_cached_authenticated_user(token)
            return HTTPStatus.OK, {
                "ok": True,
                "user": serialize_user(user),
            }

        if method == "POST" and path == "/api/auth/forgot-password/request":
            ctx.account_service.request_password_reset(email=body.get("email", ""))
            return HTTPStatus.OK, {
                "ok": True,
                "message": "קוד אימות בן 6 ספרות נשלח לכתובת האימייל שלך.",
                "latest_email": (ctx.sent_emails[-1] if ctx.sent_emails else None) if is_dev_outbox_enabled() else None,
            }

        if method == "POST" and path == "/api/auth/forgot-password/reset":
            user = ctx.account_service.reset_password_with_code(
                email=body.get("email", ""),
                code=body.get("code", ""),
                new_password=body.get("new_password", ""),
                confirm_new_password=body.get("confirm_new_password", ""),
            )
            ctx.invalidate_auth_cache(user_id=user.user_id)
            return HTTPStatus.OK, {
                "ok": True,
                "message": "הסיסמה אופסה בהצלחה! כעת ניתן להתחבר עם הסיסמה החדשה.",
                "user": serialize_user(user),
            }

        # Direct profile name update (NO verification code required)
        if method == "POST" and path == "/api/auth/profile/update-name":
            user = ctx.get_cached_authenticated_user(token)
            updated_user = ctx.credential_service.update_name(
                user_id=user.user_id,
                first_name=body.get("first_name", ""),
                last_name=body.get("last_name", ""),
            )
            ctx.invalidate_auth_cache(user_id=user.user_id)
            return HTTPStatus.OK, {
                "ok": True,
                "message": "השם הפרטי ושם המשפחה עודכנו בהצלחה!",
                "user": serialize_user(updated_user),
            }

        # Step 1a of changing email/password: Request verification code to email
        if method == "POST" and path == "/api/auth/credentials/request-code":
            user = ctx.get_cached_authenticated_user(token)
            ctx.credential_service.request_verification_code(user.user_id)
            return HTTPStatus.OK, {
                "ok": True,
                "message": f"קוד אישור נשלח למייל {user.email}.",
                "latest_email": (ctx.sent_emails[-1] if ctx.sent_emails else None) if is_dev_outbox_enabled() else None,
            }

        # Step 1b of changing email/password: Verify the 6-digit code before navigating to the clean input page
        if method == "POST" and path == "/api/auth/credentials/verify-code":
            user = ctx.get_cached_authenticated_user(token)
            ctx.credential_service.verify_code(
                user_id=user.user_id,
                code=body.get("code", ""),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "הקוד אומת בהצלחה!",
            }

        # Step 2 (Clean Page - Email): Change email using verified code
        if method == "POST" and path == "/api/auth/credentials/change-email":
            user = ctx.get_cached_authenticated_user(token)
            old_email = user.email
            updated_user = ctx.credential_service.change_email(
                user_id=user.user_id,
                code=body.get("code", ""),
                new_email=body.get("new_email", ""),
            )
            ctx.sync_user_email_change(old_email, updated_user.email)
            ctx.invalidate_auth_cache(user_id=user.user_id)
            return HTTPStatus.OK, {
                "ok": True,
                "message": "כתובת האימייל עודכנה בהצלחה!",
                "user": serialize_user(updated_user),
            }

        # Step 2 (Clean Page - Password): Change password using verified code
        if method == "POST" and path == "/api/auth/credentials/change-password":
            user = ctx.get_cached_authenticated_user(token)
            updated_user = ctx.credential_service.change_password(
                user_id=user.user_id,
                code=body.get("code", ""),
                new_password=body.get("new_password", ""),
                confirm_new_password=body.get("confirm_new_password", ""),
            )
            ctx.invalidate_auth_cache(user_id=user.user_id)
            return HTTPStatus.OK, {
                "ok": True,
                "message": "הסיסמה עודכנה בהצלחה!",
                "user": serialize_user(updated_user),
            }

        if method == "POST" and path == "/api/auth/credentials/delete-account":
            user = ctx.get_cached_authenticated_user(token)
            deleted_email = user.email
            ctx.credential_service.delete_account(
                user_id=user.user_id,
                code=body.get("code", ""),
            )
            ctx.cascade_delete_user_data(deleted_email)
            ctx.invalidate_auth_cache(user_id=user.user_id)
            return HTTPStatus.OK, {
                "ok": True,
                "message": "החשבון נמחק לצמיתות.",
            }

        if method == "GET" and path == "/api/auth/dev-emails":
            if not is_dev_outbox_enabled():
                return HTTPStatus.FORBIDDEN, {
                    "ok": False,
                    "error": "תיבת המיילים לפיתוח מושבתת במצב ייצור.",
                }
            return HTTPStatus.OK, {
                "ok": True,
                "emails": list(reversed(ctx.sent_emails[-10:])),
            }

        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}

    except ValidationError as exc:
        return HTTPStatus.BAD_REQUEST, {
            "ok": False,
            "error": "; ".join(exc.errors),
            "errors": exc.errors,
        }
    except DuplicateUserError as exc:
        return HTTPStatus.CONFLICT, {
            "ok": False,
            "error": str(exc),
        }
    except AuthenticationError as exc:
        return HTTPStatus.UNAUTHORIZED, {
            "ok": False,
            "error": str(exc),
        }


def create_request_handler(ctx: UserAccountsAppContext):
    static_cache_lock = threading.Lock()
    static_cache: Dict[str, Tuple[Tuple[float, int], bytes, bytes]] = {}

    class UserAccountsHTTPRequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _accepts_gzip(self) -> bool:
            return "gzip" in (self.headers.get("Accept-Encoding") or "").lower()

        def _send_json(self, status_code: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
            use_gzip = len(raw) > 1024 and self._accepts_gzip()
            body_bytes = gzip.compress(raw, compresslevel=5) if use_gzip else raw
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if use_gzip:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body_bytes)))
            self.end_headers()
            self.wfile.write(body_bytes)

        def _serve_static(self, rel_path: str, content_type: str) -> None:
            full_path = os.path.join(FRONTEND_DIR, rel_path)
            if not os.path.isfile(full_path):
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return
            is_binary_image = content_type.startswith("image/") and "svg" not in content_type
            cache_header = "public, max-age=86400" if (is_binary_image or rel_path == "favicon.svg") else "no-cache"
            st = os.stat(full_path)
            sig = (st.st_mtime, st.st_size)
            etag = f'"{int(st.st_mtime_ns)}-{st.st_size}"'
            if_none_match = (self.headers.get("If-None-Match") or "").strip()
            if if_none_match == etag:
                self.send_response(HTTPStatus.NOT_MODIFIED)
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", cache_header)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            with static_cache_lock:
                cached = static_cache.get(rel_path)
                if cached is not None and cached[0] == sig:
                    raw, compressed = cached[1], cached[2]
                else:
                    with open(full_path, "rb") as f:
                        raw = f.read()
                    compressed = (
                        gzip.compress(raw, compresslevel=5)
                        if (not is_binary_image and len(raw) > 1024)
                        else b""
                    )
                    static_cache[rel_path] = (sig, raw, compressed)
            use_gzip = bool(compressed) and self._accepts_gzip()
            body_bytes = compressed if use_gzip else raw
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache_header)
            if use_gzip:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body_bytes)))
            self.end_headers()
            self.wfile.write(body_bytes)

        def _extract_bearer_token(self) -> Optional[str]:
            auth_header = self.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                return auth_header[len("Bearer "):].strip()
            return None

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            raw_qs = parse_qs(parsed.query)
            query_params = {k: v[0] for k, v in raw_qs.items() if v}

            if path.startswith("/api/"):
                try:
                    status, payload = handle_api_request(
                        ctx, "GET", path, {}, self._extract_bearer_token(), query_params
                    )
                except SupabaseError:
                    status, payload = HTTPStatus.SERVICE_UNAVAILABLE, {
                        "ok": False,
                        "error": "שגיאת תקשורת מול מסד הנתונים. נסה שוב בעוד רגע.",
                    }
                except Exception:
                    status, payload = HTTPStatus.INTERNAL_SERVER_ERROR, {
                        "ok": False,
                        "error": "שגיאת שרת פנימית.",
                    }
                self._send_json(status, payload)
                return

            if path in ("/", "/index.html"):
                self._serve_static("index.html", "text/html; charset=utf-8")
            elif path.startswith("/css/") and ".." not in path and path.endswith(".css"):
                self._serve_static(path.lstrip("/"), "text/css; charset=utf-8")
            elif path.startswith("/js/") and ".." not in path and path.endswith(".js"):
                self._serve_static(path.lstrip("/"), "application/javascript; charset=utf-8")
            elif path == "/styles.css":
                self._serve_static("css/base.css", "text/css; charset=utf-8")
            elif path == "/app.js":
                self._serve_static("js/theme.js", "application/javascript; charset=utf-8")
            elif path in ("/favicon.svg", "/favicon.ico"):
                self._serve_static("favicon.svg", "image/svg+xml")
            elif path.startswith("/assets/themes/") and ".." not in path:
                rel_asset = path.lstrip("/")
                ext = os.path.splitext(rel_asset)[1].lower()
                mime_map = {
                    ".png": "image/png",
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".webp": "image/webp",
                    ".svg": "image/svg+xml",
                }
                if ext in mime_map:
                    self._serve_static(rel_asset, mime_map[ext])
                else:
                    self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            else:
                self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            raw_qs = parse_qs(parsed.query)
            query_params = {k: v[0] for k, v in raw_qs.items() if v}
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "כותרת Content-Length אינה תקינה."})
                return
            if length < 0:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "כותרת Content-Length אינה תקינה."})
                return
            if length > MAX_REQUEST_BODY_BYTES:
                self._send_json(
                    HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                    {"ok": False, "error": "גודל הבקשה חורג מהמותר (מקסימום 4MB)."},
                )
                return
            raw_body = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else "{}"
            try:
                body = json.loads(raw_body) if raw_body else {}
            except json.JSONDecodeError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "JSON לא תקין."})
                return
            if not isinstance(body, dict):
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "גוף הבקשה חייב להיות אובייקט JSON."})
                return

            try:
                status, payload = handle_api_request(
                    ctx, "POST", parsed.path, body, self._extract_bearer_token(), query_params
                )
            except SupabaseError:
                status, payload = HTTPStatus.SERVICE_UNAVAILABLE, {
                    "ok": False,
                    "error": "שגיאת תקשורת מול מסד הנתונים. נסה שוב בעוד רגע.",
                }
            except Exception:
                status, payload = HTTPStatus.INTERNAL_SERVER_ERROR, {
                    "ok": False,
                    "error": "שגיאת שרת פנימית.",
                }
            self._send_json(status, payload)

        def log_message(self, format: str, *args: Any) -> None:
            pass

    return UserAccountsHTTPRequestHandler


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    ctx = UserAccountsAppContext()
    handler_cls = create_request_handler(ctx)
    server = ThreadingHTTPServer((host, port), handler_cls)
    print(f"Evento Unified Server (Modules 1-7 | DB: {ctx.db_backend}) running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run_server(
        host=os.environ.get("EVENTO_HOST", "127.0.0.1"),
        port=int(os.environ.get("EVENTO_PORT", "8000")),
    )

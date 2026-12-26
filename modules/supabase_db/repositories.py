"""
Supabase cloud repository implementations for all 7 Evento modules.
Each repository implements the exact interface of its in-memory/SQLite counterpart.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from modules.ai_assistant.models import ChatMessage
from modules.ai_assistant.repository import AIRepository
from modules.event_collaboration.models import EventCollaborator
from modules.event_collaboration.repository import CollaborationRepository
from modules.event_management.models import Event
from modules.event_management.repository import EventRepository
from modules.guest_management.models import Guest
from modules.guest_management.repository import GuestRepository
from modules.task_management.models import EventTask
from modules.task_management.repository import TaskRepository
from modules.user_accounts.models import PasswordResetCode, User, UserSession
from modules.user_accounts.repository import UserRepository
from modules.vendor_management.models import Vendor
from modules.vendor_management.repository import VendorRepository

from .client import SupabaseRestClient


def _dt(val: str) -> datetime:
    return datetime.fromisoformat(str(val).replace("Z", "+00:00")).replace(tzinfo=None)


class SupabaseUserRepository(UserRepository):
    def __init__(self, client: SupabaseRestClient) -> None:
        super().__init__()
        self.client = client

    @staticmethod
    def _to_user(row: Dict[str, Any]) -> User:
        return User(
            user_id=row["user_id"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            password_hash=row["password_hash"],
            password_salt=row["password_salt"],
            created_at=_dt(row["created_at"]),
        )

    def save_user(self, user: User) -> User:
        self.client.upsert(
            "users",
            {
                "user_id": user.user_id,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email.strip().lower(),
                "password_hash": user.password_hash,
                "password_salt": user.password_salt,
                "created_at": user.created_at.isoformat(),
            },
            on_conflict="user_id",
            return_representation=False,
        )
        return user

    def get_by_email(self, email: str) -> Optional[User]:
        rows = self.client.select("users", {"email": f"eq.{email.strip().lower()}"}, limit=1)
        return self._to_user(rows[0]) if rows else None

    def get_by_id(self, user_id: str) -> Optional[User]:
        rows = self.client.select("users", {"user_id": f"eq.{user_id}"}, limit=1)
        return self._to_user(rows[0]) if rows else None

    def delete_user(self, user_id: str) -> bool:
        user = self.get_by_id(user_id)
        if user is None:
            return False
        self.client.delete("password_reset_codes", {"email": f"eq.{user.email.strip().lower()}"})
        self.invalidate_user_sessions(user_id)
        deleted = self.client.delete("users", {"user_id": f"eq.{user_id}"})
        return len(deleted) > 0

    def save_reset_code(self, reset_code: PasswordResetCode) -> None:
        self.client.upsert(
            "password_reset_codes",
            {
                "email": reset_code.email.strip().lower(),
                "code_hash": reset_code.code_hash,
                "code_salt": reset_code.code_salt,
                "expires_at": reset_code.expires_at.isoformat(),
                "used": bool(reset_code.used),
            },
            on_conflict="email",
            return_representation=False,
        )

    def get_reset_code(self, email: str) -> Optional[PasswordResetCode]:
        rows = self.client.select("password_reset_codes", {"email": f"eq.{email.strip().lower()}"}, limit=1)
        if not rows:
            return None
        r = rows[0]
        return PasswordResetCode(
            email=r["email"],
            code_hash=r["code_hash"],
            code_salt=r["code_salt"],
            expires_at=_dt(r["expires_at"]),
            used=bool(r["used"]),
        )

    def save_session(self, session: UserSession) -> UserSession:
        self.client.upsert(
            "user_sessions",
            {
                "session_token": session.session_token,
                "user_id": session.user_id,
                "created_at": session.created_at.isoformat(),
                "expires_at": session.expires_at.isoformat(),
                "is_active": bool(session.is_active),
            },
            on_conflict="session_token",
            return_representation=False,
        )
        return session

    def get_session(self, session_token: str) -> Optional[UserSession]:
        rows = self.client.select("user_sessions", {"session_token": f"eq.{session_token}"}, limit=1)
        if not rows:
            return None
        r = rows[0]
        return UserSession(
            session_token=r["session_token"],
            user_id=r["user_id"],
            created_at=_dt(r["created_at"]),
            expires_at=_dt(r["expires_at"]),
            is_active=bool(r["is_active"]),
        )

    def invalidate_user_sessions(self, user_id: str) -> None:
        self.client.patch("user_sessions", {"user_id": f"eq.{user_id}"}, {"is_active": False}, return_representation=False)


class SupabaseEventRepository(EventRepository):
    def __init__(self, client: SupabaseRestClient) -> None:
        super().__init__()
        self.client = client

    @staticmethod
    def _to_event(row: Dict[str, Any]) -> Event:
        raw_max = row.get("public_rsvp_max_guests")
        return Event(
            event_id=row["event_id"],
            organizer_id=row["organizer_id"],
            name=row["name"],
            event_type=row["event_type"],
            event_date=date.fromisoformat(str(row["event_date"])[:10]),
            expected_attendees=int(row["expected_attendees"]),
            public_rsvp_token=str(row.get("public_rsvp_token") or ""),
            public_rsvp_max_guests=int(raw_max) if raw_max is not None else None,
            created_at=_dt(row["created_at"]),
            updated_at=_dt(row["updated_at"]),
        )

    def save_event(self, event: Event) -> Event:
        self.client.upsert(
            "events",
            {
                "event_id": event.event_id,
                "organizer_id": event.organizer_id.strip(),
                "name": event.name.strip(),
                "event_type": event.event_type.strip(),
                "event_date": event.event_date.isoformat(),
                "expected_attendees": int(event.expected_attendees),
                "public_rsvp_token": (event.public_rsvp_token or "").strip(),
                "public_rsvp_max_guests": event.public_rsvp_max_guests,
                "created_at": event.created_at.isoformat(),
                "updated_at": event.updated_at.isoformat(),
            },
            on_conflict="event_id",
            return_representation=False,
        )
        return event

    def get_by_id(self, event_id: str) -> Optional[Event]:
        rows = self.client.select("events", {"event_id": f"eq.{event_id}"}, limit=1)
        return self._to_event(rows[0]) if rows else None

    def get_by_public_rsvp_token(self, token: str) -> Optional[Event]:
        clean = (token or "").strip()
        if not clean:
            return None
        rows = self.client.select("events", {"public_rsvp_token": f"eq.{clean}"}, limit=1)
        return self._to_event(rows[0]) if rows else None

    def list_by_organizer(self, organizer_id: str) -> List[Event]:
        rows = self.client.select(
            "events",
            {"organizer_id": f"eq.{organizer_id.strip()}"},
            order="event_date.asc,created_at.asc",
        )
        return [self._to_event(r) for r in rows]

    def delete_event(self, event_id: str) -> bool:
        deleted = self.client.delete("events", {"event_id": f"eq.{event_id}"})
        return len(deleted) > 0

    def reassign_organizer(self, old_email: str, new_email: str) -> int:
        rows = self.client.patch(
            "events",
            {"organizer_id": f"eq.{old_email.strip().lower()}"},
            {"organizer_id": new_email.strip().lower()},
        )
        return len(rows)


class SupabaseCollaborationRepository(CollaborationRepository):
    def __init__(self, client: SupabaseRestClient) -> None:
        super().__init__()
        self.client = client

    @staticmethod
    def _to_collab(row: Dict[str, Any]) -> EventCollaborator:
        return EventCollaborator(
            collaboration_id=row["collaboration_id"],
            event_id=row["event_id"],
            owner_organizer_id=row["owner_organizer_id"],
            collaborator_email=row["collaborator_email"],
            role=row["role"],
            created_at=_dt(row["created_at"]),
        )

    def save_collaborator(self, record: EventCollaborator) -> EventCollaborator:
        self.client.upsert(
            "event_collaborators",
            {
                "collaboration_id": record.collaboration_id,
                "event_id": record.event_id.strip(),
                "owner_organizer_id": record.owner_organizer_id.strip().lower(),
                "collaborator_email": record.collaborator_email.strip().lower(),
                "role": record.role.strip(),
                "created_at": record.created_at.isoformat(),
            },
            on_conflict="collaboration_id",
            return_representation=False,
        )
        return record

    def get_by_event_and_email(self, event_id: str, collaborator_email: str) -> Optional[EventCollaborator]:
        rows = self.client.select(
            "event_collaborators",
            {
                "event_id": f"eq.{event_id.strip()}",
                "collaborator_email": f"eq.{collaborator_email.strip().lower()}",
            },
            limit=1,
        )
        return self._to_collab(rows[0]) if rows else None

    def list_by_event(self, event_id: str) -> List[EventCollaborator]:
        rows = self.client.select(
            "event_collaborators",
            {"event_id": f"eq.{event_id.strip()}"},
            order="created_at.asc",
        )
        return [self._to_collab(r) for r in rows]

    def list_by_collaborator_email(self, collaborator_email: str) -> List[EventCollaborator]:
        rows = self.client.select(
            "event_collaborators",
            {"collaborator_email": f"eq.{collaborator_email.strip().lower()}"},
            order="created_at.asc",
        )
        return [self._to_collab(r) for r in rows]

    def remove_collaborator(self, event_id: str, collaborator_email: str) -> bool:
        deleted = self.client.delete(
            "event_collaborators",
            {
                "event_id": f"eq.{event_id.strip()}",
                "collaborator_email": f"eq.{collaborator_email.strip().lower()}",
            },
        )
        return len(deleted) > 0

    def delete_by_event(self, event_id: str) -> int:
        deleted = self.client.delete("event_collaborators", {"event_id": f"eq.{event_id.strip()}"})
        return len(deleted)

    def delete_by_collaborator_email(self, collaborator_email: str) -> int:
        deleted = self.client.delete(
            "event_collaborators",
            {"collaborator_email": f"eq.{collaborator_email.strip().lower()}"},
        )
        return len(deleted)

    def update_email_references(self, old_email: str, new_email: str) -> int:
        old_clean = old_email.strip().lower()
        new_clean = new_email.strip().lower()
        r1 = self.client.patch("event_collaborators", {"owner_organizer_id": f"eq.{old_clean}"}, {"owner_organizer_id": new_clean})
        r2 = self.client.patch("event_collaborators", {"collaborator_email": f"eq.{old_clean}"}, {"collaborator_email": new_clean})
        return len(r1) + len(r2)


class SupabaseVendorRepository(VendorRepository):
    def __init__(self, client: SupabaseRestClient) -> None:
        super().__init__()
        self.client = client

    @staticmethod
    def _to_vendor(row: Dict[str, Any]) -> Vendor:
        return Vendor(
            vendor_id=row["vendor_id"],
            event_id=row["event_id"],
            created_by=row["created_by"],
            name=row["name"],
            category=row["category"],
            phone=row.get("phone", ""),
            email=row.get("email", ""),
            notes=row.get("notes", ""),
            quoted_price=float(row.get("quoted_price", 0)),
            deposit=float(row.get("deposit", 0)),
            payment_status=row.get("payment_status", "not_paid"),
            is_selected=bool(row.get("is_selected", False)),
            created_at=_dt(row["created_at"]),
            updated_at=_dt(row["updated_at"]),
        )

    def save_vendor(self, vendor: Vendor) -> Vendor:
        self.client.upsert(
            "vendors",
            {
                "vendor_id": vendor.vendor_id,
                "event_id": vendor.event_id,
                "created_by": vendor.created_by,
                "name": vendor.name,
                "category": vendor.category,
                "phone": vendor.phone,
                "email": vendor.email,
                "notes": vendor.notes,
                "quoted_price": float(vendor.quoted_price),
                "deposit": float(vendor.deposit),
                "payment_status": vendor.payment_status,
                "is_selected": bool(vendor.is_selected),
                "created_at": vendor.created_at.isoformat(),
                "updated_at": vendor.updated_at.isoformat(),
            },
            on_conflict="vendor_id",
            return_representation=False,
        )
        return vendor

    def get_by_id(self, vendor_id: str) -> Optional[Vendor]:
        rows = self.client.select("vendors", {"vendor_id": f"eq.{vendor_id}"}, limit=1)
        return self._to_vendor(rows[0]) if rows else None

    def list_by_event(self, event_id: str, category: Optional[str] = None) -> List[Vendor]:
        filters = {"event_id": f"eq.{event_id}"}
        if category:
            filters["category"] = f"eq.{category}"
        rows = self.client.select("vendors", filters, order="category.asc,name.asc")
        return [self._to_vendor(r) for r in rows]

    def delete_vendor(self, vendor_id: str) -> bool:
        deleted = self.client.delete("vendors", {"vendor_id": f"eq.{vendor_id}"})
        return len(deleted) > 0

    def delete_by_event(self, event_id: str) -> int:
        deleted = self.client.delete("vendors", {"event_id": f"eq.{event_id}"})
        return len(deleted)


class SupabaseAIRepository(AIRepository):
    def __init__(self, client: SupabaseRestClient) -> None:
        super().__init__()
        self.client = client

    @staticmethod
    def _to_message(row: Dict[str, Any]) -> ChatMessage:
        return ChatMessage(
            message_id=row["message_id"],
            event_id=row["event_id"],
            user_id=row["user_id"],
            role=row["role"],
            content=row["content"],
            source=row.get("source", "context_engine"),
            created_at=_dt(row["created_at"]),
        )

    def save_message(self, message: ChatMessage) -> ChatMessage:
        self.client.upsert(
            "ai_messages",
            {
                "message_id": message.message_id,
                "event_id": message.event_id,
                "user_id": message.user_id,
                "role": message.role,
                "content": message.content,
                "source": message.source,
                "created_at": message.created_at.isoformat(),
            },
            on_conflict="message_id",
            return_representation=False,
        )
        return message

    def list_by_event(self, event_id: str, limit: int = 50) -> List[ChatMessage]:
        rows = self.client.select(
            "ai_messages",
            {"event_id": f"eq.{event_id}"},
            order="created_at.desc",
            limit=limit if limit > 0 else None,
        )
        messages = [self._to_message(r) for r in reversed(rows)]
        return messages

    def clear_by_event(self, event_id: str) -> int:
        deleted = self.client.delete("ai_messages", {"event_id": f"eq.{event_id}"})
        return len(deleted)


class SupabaseGuestRepository(GuestRepository):
    def __init__(self, client: SupabaseRestClient) -> None:
        super().__init__()
        self.client = client

    @staticmethod
    def _to_guest(row: Dict[str, Any]) -> Guest:
        raw_max = row.get("max_guests")
        return Guest(
            guest_id=row["guest_id"],
            event_id=row["event_id"],
            created_by=row["created_by"],
            name=row["name"],
            email=row.get("email", ""),
            phone=row.get("phone", ""),
            rsvp_status=row.get("rsvp_status", "pending"),
            plus_ones=int(row.get("plus_ones", 0)),
            dietary_notes=row.get("dietary_notes", ""),
            rsvp_token=row["rsvp_token"],
            max_guests=int(raw_max) if raw_max is not None else None,
            attending_count=int(row.get("attending_count", 0)),
            declined_count=int(row.get("declined_count", 0)),
            maybe_count=int(row.get("maybe_count", 0)),
            created_at=_dt(row["created_at"]),
            updated_at=_dt(row["updated_at"]),
        )

    def save_guest(self, guest: Guest) -> Guest:
        self.client.upsert(
            "guests",
            {
                "guest_id": guest.guest_id,
                "event_id": guest.event_id,
                "created_by": guest.created_by,
                "name": guest.name,
                "email": guest.email,
                "phone": guest.phone,
                "rsvp_status": guest.rsvp_status,
                "plus_ones": int(guest.plus_ones),
                "dietary_notes": guest.dietary_notes,
                "rsvp_token": guest.rsvp_token,
                "max_guests": guest.max_guests,
                "attending_count": int(guest.attending_count),
                "declined_count": int(guest.declined_count),
                "maybe_count": int(guest.maybe_count),
                "created_at": guest.created_at.isoformat(),
                "updated_at": guest.updated_at.isoformat(),
            },
            on_conflict="guest_id",
            return_representation=False,
        )
        return guest

    def get_by_id(self, guest_id: str) -> Optional[Guest]:
        rows = self.client.select("guests", {"guest_id": f"eq.{guest_id}"}, limit=1)
        return self._to_guest(rows[0]) if rows else None

    def get_by_token(self, rsvp_token: str) -> Optional[Guest]:
        rows = self.client.select("guests", {"rsvp_token": f"eq.{rsvp_token}"}, limit=1)
        return self._to_guest(rows[0]) if rows else None

    def list_by_event(
        self,
        event_id: str,
        rsvp_status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Guest]:
        filters = {"event_id": f"eq.{event_id}"}
        if rsvp_status:
            filters["rsvp_status"] = f"eq.{rsvp_status}"
        rows = self.client.select("guests", filters, order="created_at.asc")
        guests = [self._to_guest(r) for r in rows]
        if search and search.strip():
            q = search.strip().lower()
            guests = [
                g for g in guests
                if q in g.name.lower() or q in g.email.lower() or q in g.phone.lower()
            ]
        return guests

    def delete_guest(self, guest_id: str) -> bool:
        deleted = self.client.delete("guests", {"guest_id": f"eq.{guest_id}"})
        return len(deleted) > 0

    def delete_by_event(self, event_id: str) -> int:
        deleted = self.client.delete("guests", {"event_id": f"eq.{event_id}"})
        return len(deleted)


class SupabaseTaskRepository(TaskRepository):
    def __init__(self, client: SupabaseRestClient) -> None:
        super().__init__()
        self.client = client

    @staticmethod
    def _to_task(row: Dict[str, Any]) -> EventTask:
        return EventTask(
            task_id=row["task_id"],
            event_id=row["event_id"],
            created_by=row["created_by"],
            title=row["title"],
            due_date=row.get("due_date", ""),
            priority=row.get("priority", "medium"),
            status=row.get("status", "todo"),
            notes=row.get("notes", ""),
            created_at=_dt(row["created_at"]),
            updated_at=_dt(row["updated_at"]),
        )

    def save_task(self, task: EventTask) -> EventTask:
        self.client.upsert(
            "event_tasks",
            {
                "task_id": task.task_id,
                "event_id": task.event_id,
                "created_by": task.created_by,
                "title": task.title,
                "due_date": task.due_date,
                "priority": task.priority,
                "status": task.status,
                "notes": task.notes,
                "created_at": task.created_at.isoformat(),
                "updated_at": task.updated_at.isoformat(),
            },
            on_conflict="task_id",
            return_representation=False,
        )
        return task

    def get_by_id(self, task_id: str) -> Optional[EventTask]:
        rows = self.client.select("event_tasks", {"task_id": f"eq.{task_id}"}, limit=1)
        return self._to_task(rows[0]) if rows else None

    def list_by_event(self, event_id: str, status: Optional[str] = None) -> List[EventTask]:
        filters = {"event_id": f"eq.{event_id}"}
        if status:
            filters["status"] = f"eq.{status}"
        rows = self.client.select("event_tasks", filters, order="created_at.asc")
        tasks = [self._to_task(r) for r in rows]
        tasks.sort(key=lambda t: (t.status == "done", t.due_date or "9999-12-31", t.created_at))
        return tasks

    def delete_task(self, task_id: str) -> bool:
        deleted = self.client.delete("event_tasks", {"task_id": f"eq.{task_id}"})
        return len(deleted) > 0

    def delete_by_event(self, event_id: str) -> int:
        deleted = self.client.delete("event_tasks", {"event_id": f"eq.{event_id}"})
        return len(deleted)

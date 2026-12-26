"""
Business logic for Guest Management & Public Guest RSVP Portal (Epics #1 & #21).
Access control is injected via `access_checker` for Zero Backend Coupling.
"""

import secrets
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from .importer import parse_guest_spreadsheet
from .models import RSVP_STATUSES, Guest
from .repository import GuestRepository
from .validators import (
    GuestValidationError,
    derive_rsvp_status,
    validate_guest_data,
    validate_max_guests,
    validate_rsvp_response,
    validate_split_counts,
)

AccessChecker = Callable[[str, str], Optional[str]]


class GuestNotFoundError(Exception):
    """Raised when a guest or RSVP token does not exist."""


class GuestPermissionError(Exception):
    """Raised when a user lacks permission to view or edit an event's guest list."""


def _deny_all(event_id: str, user_id: str) -> Optional[str]:
    return None


class GuestManagementService:
    def __init__(
        self,
        repository: Optional[GuestRepository] = None,
        access_checker: Optional[AccessChecker] = None,
    ) -> None:
        self.repository = repository or GuestRepository()
        self.access_checker = access_checker or _deny_all

    def _require(self, event_id: str, user_id: str, need: str) -> None:
        if not event_id or not str(event_id).strip():
            raise GuestValidationError(["מזהה אירוע (event_id) הוא שדה חובה."])
        if not user_id or not str(user_id).strip():
            raise GuestPermissionError("יש להתחבר כדי לנהל מוזמנים.")
        level = self.access_checker(event_id.strip(), user_id.strip().lower())
        if level is None:
            raise GuestPermissionError("אין לך הרשאה לגשת למוזמני אירוע זה.")
        if need == "edit" and level != "edit":
            raise GuestPermissionError("יש לך הרשאת צפייה בלבד – לא ניתן לערוך מוזמנים באירוע זה.")

    def _get_checked(self, guest_id: str, user_id: str, need: str) -> Guest:
        guest = self.repository.get_by_id(guest_id or "")
        if guest is None:
            raise GuestNotFoundError("המוזמן המבוקש לא נמצא.")
        self._require(guest.event_id, user_id, need)
        return guest

    @staticmethod
    def _normalize_phone(phone: str) -> str:
        return "".join(ch for ch in (phone or "") if ch.isdigit())

    def _ensure_no_duplicate_contact(
        self,
        event_id: str,
        email: str,
        phone: str,
        exclude_guest_id: Optional[str] = None,
    ) -> None:
        clean_email = email.strip().lower()
        clean_phone = self._normalize_phone(phone)
        if not clean_email and not clean_phone:
            return
        for existing in self.repository.list_by_event(event_id.strip()):
            if exclude_guest_id and existing.guest_id == exclude_guest_id:
                continue
            if clean_email and existing.email.strip().lower() == clean_email:
                raise GuestValidationError(["מוזמן עם כתובת אימייל זו כבר קיים ברשימת המוזמנים של האירוע."])
            if clean_phone and self._normalize_phone(existing.phone) == clean_phone:
                raise GuestValidationError(["מוזמן עם מספר טלפון זה כבר קיים ברשימת המוזמנים של האירוע."])

    def add_guest(self, event_id: str, user_id: str, **fields: Any) -> Guest:
        self._require(event_id, user_id, "edit")
        name = str(fields.get("name") or "")
        email = str(fields.get("email") or "")
        phone = str(fields.get("phone") or "")
        rsvp_status = str(fields.get("rsvp_status") or "pending").strip().lower()
        dietary_notes = str(fields.get("dietary_notes") or "")
        max_guests = validate_max_guests(fields.get("max_guests"))
        plus_ones = validate_guest_data(
            name=name,
            email=email,
            phone=phone,
            rsvp_status=rsvp_status,
            plus_ones=fields.get("plus_ones", 0),
            dietary_notes=dietary_notes,
        )
        self._ensure_no_duplicate_contact(event_id, email, phone)

        has_split = any(fields.get(k) is not None for k in ("attending_count", "declined_count", "maybe_count"))
        if has_split:
            att, dec, may = validate_split_counts(
                attending_count=fields.get("attending_count") or 0,
                declined_count=fields.get("declined_count") or 0,
                maybe_count=fields.get("maybe_count") or 0,
                max_guests=max_guests,
            )
            rsvp_status = derive_rsvp_status(att, dec, may)
            plus_ones = max(att - 1, 0)
        else:
            if rsvp_status == "attending":
                att, dec, may = 1 + plus_ones, 0, 0
            elif rsvp_status == "declined":
                att, dec, may = 0, 1, 0
            elif rsvp_status == "maybe":
                att, dec, may = 0, 0, 1
            else:
                att, dec, may = 0, 0, 0
            validate_split_counts(att, dec, may, max_guests=max_guests)

        now = datetime.utcnow()
        guest = Guest(
            guest_id=str(uuid.uuid4()),
            event_id=event_id.strip(),
            created_by=user_id.strip().lower(),
            name=name.strip(),
            email=email.strip().lower(),
            phone=phone.strip(),
            rsvp_status=rsvp_status,
            plus_ones=plus_ones,
            dietary_notes=dietary_notes.strip(),
            rsvp_token=secrets.token_urlsafe(16),
            max_guests=max_guests,
            attending_count=att,
            declined_count=dec,
            maybe_count=may,
            created_at=now,
            updated_at=now,
        )
        return self.repository.save_guest(guest)

    def update_guest(self, guest_id: str, user_id: str, **changes: Any) -> Guest:
        guest = self._get_checked(guest_id, user_id, "edit")
        name = str(changes["name"]) if changes.get("name") is not None else guest.name
        email = str(changes["email"]) if changes.get("email") is not None else guest.email
        phone = str(changes["phone"]) if changes.get("phone") is not None else guest.phone
        rsvp_status = (
            str(changes["rsvp_status"]).strip().lower()
            if changes.get("rsvp_status") is not None
            else guest.rsvp_status
        )
        dietary_notes = (
            str(changes["dietary_notes"])
            if changes.get("dietary_notes") is not None
            else guest.dietary_notes
        )
        max_guests = (
            validate_max_guests(changes["max_guests"])
            if "max_guests" in changes
            else guest.max_guests
        )
        plus_raw = changes["plus_ones"] if changes.get("plus_ones") is not None else guest.plus_ones
        plus_ones = validate_guest_data(
            name=name,
            email=email,
            phone=phone,
            rsvp_status=rsvp_status,
            plus_ones=plus_raw,
            dietary_notes=dietary_notes,
        )
        self._ensure_no_duplicate_contact(guest.event_id, email, phone, exclude_guest_id=guest.guest_id)

        has_split = any(k in changes and changes[k] is not None for k in ("attending_count", "declined_count", "maybe_count"))
        if has_split:
            att, dec, may = validate_split_counts(
                attending_count=changes.get("attending_count") if changes.get("attending_count") is not None else guest.attending_count,
                declined_count=changes.get("declined_count") if changes.get("declined_count") is not None else guest.declined_count,
                maybe_count=changes.get("maybe_count") if changes.get("maybe_count") is not None else guest.maybe_count,
                max_guests=max_guests,
            )
            rsvp_status = derive_rsvp_status(att, dec, may)
            plus_ones = max(att - 1, 0)
        elif changes.get("rsvp_status") is not None or changes.get("plus_ones") is not None:
            if rsvp_status == "attending":
                att, dec, may = 1 + plus_ones, 0, 0
            elif rsvp_status == "declined":
                att, dec, may = 0, 1, 0
            elif rsvp_status == "maybe":
                att, dec, may = 0, 0, 1
            else:
                att, dec, may = 0, 0, 0
            validate_split_counts(att, dec, may, max_guests=max_guests)
        else:
            att, dec, may = validate_split_counts(
                guest.attending_count, guest.declined_count, guest.maybe_count, max_guests=max_guests
            )

        guest.name = name.strip()
        guest.email = email.strip().lower()
        guest.phone = phone.strip()
        guest.rsvp_status = rsvp_status
        guest.plus_ones = plus_ones
        guest.dietary_notes = dietary_notes.strip()
        guest.max_guests = max_guests
        guest.attending_count = att
        guest.declined_count = dec
        guest.maybe_count = may
        guest.updated_at = datetime.utcnow()
        return self.repository.save_guest(guest)

    def delete_guest(self, guest_id: str, user_id: str) -> bool:
        self._get_checked(guest_id, user_id, "edit")
        return self.repository.delete_guest(guest_id)

    def list_guests(
        self,
        event_id: str,
        user_id: str,
        rsvp_status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Guest]:
        self._require(event_id, user_id, "view")
        if rsvp_status and rsvp_status not in RSVP_STATUSES:
            raise GuestValidationError(["סטטוס הסינון אינו תקין."])
        return self.repository.list_by_event(event_id.strip(), rsvp_status or None, search)

    def import_guests(
        self,
        event_id: str,
        user_id: str,
        filename: str,
        raw_bytes: bytes,
    ) -> Dict[str, Any]:
        """
        Imports guests from an uploaded .xlsx or .csv file into the given event.
        Validates each row independently so valid guests are imported while duplicate
        or malformed rows are skipped and reported by row number.
        """
        self._require(event_id, user_id, "edit")
        parsed_rows = parse_guest_spreadsheet(filename, raw_bytes)
        imported: List[Guest] = []
        row_errors: List[str] = []
        for row_num, fields in parsed_rows:
            try:
                guest = self.add_guest(event_id, user_id, **fields)
                imported.append(guest)
            except GuestValidationError as exc:
                row_errors.append(f"שורה {row_num}: {'; '.join(exc.errors)}")
        return {
            "imported_count": len(imported),
            "skipped_count": len(row_errors),
            "errors": row_errors,
            "guests": imported,
        }

    # ---------- Public Guest RSVP Portal (No login required — Epic #21) ----------
    def get_public_rsvp(self, rsvp_token: str) -> Guest:
        token = (rsvp_token or "").strip()
        if not token:
            raise GuestNotFoundError("קישור ההזמנה אינו תקין.")
        guest = self.repository.get_by_token(token)
        if guest is None:
            raise GuestNotFoundError("קישור ההזמנה לא נמצא או פג תוקפו.")
        return guest

    def submit_public_rsvp(
        self,
        rsvp_token: str,
        rsvp_status: str = "",
        plus_ones: Any = 0,
        dietary_notes: str = "",
        attending_count: Any = None,
        declined_count: Any = None,
        maybe_count: Any = None,
    ) -> Guest:
        guest = self.get_public_rsvp(rsvp_token)
        clean_status, parsed_plus, clean_notes, att, dec, may = validate_rsvp_response(
            rsvp_status=rsvp_status,
            plus_ones=plus_ones,
            dietary_notes=dietary_notes,
            attending_count=attending_count,
            declined_count=declined_count,
            maybe_count=maybe_count,
            max_guests=guest.max_guests,
        )
        guest.rsvp_status = clean_status
        guest.plus_ones = parsed_plus
        guest.dietary_notes = clean_notes
        guest.attending_count = att
        guest.declined_count = dec
        guest.maybe_count = may
        guest.updated_at = datetime.utcnow()
        return self.repository.save_guest(guest)

    def register_public_guest(
        self,
        event_id: str,
        name: str,
        email: str = "",
        phone: str = "",
        dietary_notes: str = "",
        attending_count: Any = 1,
        declined_count: Any = 0,
        maybe_count: Any = 0,
        max_guests: Optional[int] = None,
    ) -> Guest:
        """Self-registration via an event's open public link (no login required)."""
        if not event_id or not str(event_id).strip():
            raise GuestValidationError(["מזהה אירוע חסר."])
        parsed_max = validate_max_guests(max_guests)
        validate_guest_data(
            name=name,
            email=email,
            phone=phone,
            rsvp_status="pending",
            plus_ones=0,
            dietary_notes=dietary_notes,
        )
        self._ensure_no_duplicate_contact(event_id.strip(), email, phone)
        att, dec, may = validate_split_counts(
            attending_count=attending_count,
            declined_count=declined_count,
            maybe_count=maybe_count,
            max_guests=parsed_max,
        )
        if att + dec + may == 0:
            raise GuestValidationError(["יש לציין לפחות משתתף אחד (מגיע, לא יודע או לא מגיע)."])
        rsvp_status = derive_rsvp_status(att, dec, may)
        plus_ones = max(att - 1, 0)
        now = datetime.utcnow()
        guest = Guest(
            guest_id=str(uuid.uuid4()),
            event_id=event_id.strip(),
            created_by="public_registration",
            name=str(name).strip(),
            email=str(email or "").strip().lower(),
            phone=str(phone or "").strip(),
            rsvp_status=rsvp_status,
            plus_ones=plus_ones,
            dietary_notes=str(dietary_notes or "").strip(),
            rsvp_token=secrets.token_urlsafe(12),
            max_guests=parsed_max,
            attending_count=att,
            declined_count=dec,
            maybe_count=may,
            created_at=now,
            updated_at=now,
        )
        return self.repository.save_guest(guest)

    @staticmethod
    def summary(guests: List[Guest]) -> Dict[str, Any]:
        total_attending_people = sum(g.attending_count for g in guests)
        total_declined_people = sum(g.declined_count for g in guests)
        total_maybe_people = sum(g.maybe_count for g in guests)
        total_unanswered_people = sum(
            g.unanswered_count for g in guests if g.unanswered_count is not None
        )
        return {
            "total_guests": len(guests),
            "attending": sum(1 for g in guests if g.rsvp_status == "attending"),
            "pending": sum(1 for g in guests if g.rsvp_status == "pending"),
            "declined": sum(1 for g in guests if g.rsvp_status == "declined"),
            "maybe": sum(1 for g in guests if g.rsvp_status == "maybe"),
            "confirmed_headcount": total_attending_people,
            "total_attending_people": total_attending_people,
            "total_declined_people": total_declined_people,
            "total_maybe_people": total_maybe_people,
            "total_unanswered_people": total_unanswered_people,
        }

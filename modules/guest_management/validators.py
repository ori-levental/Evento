"""
Input validation for Guest Management & Public RSVP Portal.
Supports per-invitation max_guests (finite integer >= 1 or None for unlimited)
and split RSVP counts (attending_count, declined_count, maybe_count) with partial responses.
"""

import re
from typing import List, Optional, Tuple

from .models import RSVP_STATUSES

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^[\d\-\+\s\(\)]{7,20}$")


class GuestValidationError(Exception):
    def __init__(self, errors: List[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def derive_rsvp_status(attending_count: int, declined_count: int, maybe_count: int) -> str:
    if attending_count > 0:
        return "attending"
    if maybe_count > 0:
        return "maybe"
    if declined_count > 0:
        return "declined"
    return "pending"


def validate_max_guests(max_guests: object) -> Optional[int]:
    if max_guests in (None, ""):
        return None
    try:
        parsed = int(max_guests)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        raise GuestValidationError(["מספר הנפשות המקסימלי חייב להיות מספר שלם חיובי או ריק (ללא הגבלה)."])
    if parsed < 1:
        raise GuestValidationError(["מספר הנפשות המקסימלי חייב להיות לפחות 1 (או ריק ללא הגבלה)."])
    return parsed


def validate_split_counts(
    attending_count: object = 0,
    declined_count: object = 0,
    maybe_count: object = 0,
    max_guests: Optional[int] = None,
) -> Tuple[int, int, int]:
    errors: List[str] = []
    parsed: List[int] = []
    labels = ("מגיעים", "לא מגיעים", "לא יודעים")
    for raw, label in zip((attending_count, declined_count, maybe_count), labels):
        try:
            val = int(raw if raw not in (None, "") else 0)  # type: ignore[arg-type]
            if val < 0:
                errors.append(f"מספר הנפשות בקטגוריית '{label}' לא יכול להיות שלילי.")
                val = 0
        except (ValueError, TypeError):
            errors.append(f"מספר הנפשות בקטגוריית '{label}' חייב להיות מספר שלם.")
            val = 0
        parsed.append(val)

    att, dec, may = parsed[0], parsed[1], parsed[2]
    total = att + dec + may
    if max_guests is not None and total > max_guests:
        errors.append(
            f"סה״כ הנפשות שהוזנו ({total}) חורג ממספר הנפשות המקסימלי שהוגדר להזמנה זו ({max_guests})."
        )
    if errors:
        raise GuestValidationError(errors)
    return att, dec, may


def validate_guest_data(
    name: str,
    email: str = "",
    phone: str = "",
    rsvp_status: str = "pending",
    plus_ones: object = 0,
    dietary_notes: str = "",
) -> int:
    errors: List[str] = []
    clean_name = (name or "").strip()
    clean_email = (email or "").strip()
    clean_phone = (phone or "").strip()
    clean_status = (rsvp_status or "pending").strip().lower()
    clean_notes = (dietary_notes or "").strip()

    if not clean_name:
        errors.append("שם המוזמן הוא שדה חובה.")
    elif len(clean_name) > 80:
        errors.append("שם המוזמן לא יכול לעלות על 80 תווים.")

    if clean_email and not _EMAIL_RE.match(clean_email):
        errors.append("כתובת האימייל של המוזמן אינה תקינה.")

    if clean_phone and not _PHONE_RE.match(clean_phone):
        errors.append("מספר הטלפון של המוזמן אינו תקין.")

    if clean_status not in RSVP_STATUSES:
        errors.append("סטטוס אישור ההגעה אינו תקין.")

    parsed_plus = 0
    try:
        parsed_plus = int(plus_ones if plus_ones not in (None, "") else 0)  # type: ignore[arg-type]
        if parsed_plus < 0 or parsed_plus > 10:
            errors.append("מספר המלווים (Plus Ones) חייב להיות בין 0 ל-10.")
    except (ValueError, TypeError):
        errors.append("מספר המלווים חייב להיות מספר שלם.")

    if len(clean_notes) > 300:
        errors.append("הערות התזונה לא יכולות לעלות על 300 תווים.")

    if errors:
        raise GuestValidationError(errors)
    return parsed_plus


def validate_rsvp_response(
    rsvp_status: str = "",
    plus_ones: object = 0,
    dietary_notes: str = "",
    attending_count: object = None,
    declined_count: object = None,
    maybe_count: object = None,
    max_guests: Optional[int] = None,
) -> Tuple[str, int, str, int, int, int]:
    clean_notes = (dietary_notes or "").strip()
    if len(clean_notes) > 300:
        raise GuestValidationError(["הערות התזונה לא יכולות לעלות על 300 תווים."])

    has_split = any(v is not None for v in (attending_count, declined_count, maybe_count))
    if has_split:
        att, dec, may = validate_split_counts(
            attending_count=attending_count if attending_count is not None else 0,
            declined_count=declined_count if declined_count is not None else 0,
            maybe_count=maybe_count if maybe_count is not None else 0,
            max_guests=max_guests,
        )
        derived_status = derive_rsvp_status(att, dec, may)
        derived_plus = max(att - 1, 0)
        return derived_status, derived_plus, clean_notes, att, dec, may

    errors: List[str] = []
    clean_status = (rsvp_status or "").strip().lower()
    if clean_status not in ("attending", "declined", "maybe"):
        errors.append("יש לבחור 'מגיע' (attending), 'לא מגיע' (declined) או 'לא יודע' (maybe).")

    parsed_plus = 0
    try:
        parsed_plus = int(plus_ones if plus_ones not in (None, "") else 0)  # type: ignore[arg-type]
        if parsed_plus < 0 or parsed_plus > 10:
            errors.append("מספר המלווים (Plus Ones) חייב להיות בין 0 ל-10.")
    except (ValueError, TypeError):
        errors.append("מספר המלווים חייב להיות מספר שלם.")

    if errors:
        raise GuestValidationError(errors)

    if clean_status == "attending":
        att, dec, may = 1 + parsed_plus, 0, 0
    elif clean_status == "declined":
        parsed_plus = 0
        att, dec, may = 0, 1, 0
    else:
        parsed_plus = 0
        att, dec, may = 0, 0, 1

    if max_guests is not None and (att + dec + may) > max_guests:
        raise GuestValidationError(
            [f"סה״כ הנפשות ({att + dec + may}) חורג מהמכסה המקסימלית שהוגדרה להזמנה זו ({max_guests})."]
        )
    return clean_status, parsed_plus, clean_notes, att, dec, may

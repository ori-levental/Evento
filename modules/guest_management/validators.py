"""
Input validation for Guest Management & Public RSVP Portal.
"""

import re
from typing import List, Tuple

from .models import RSVP_STATUSES

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^[\d\-\+\s\(\)]{7,20}$")


class GuestValidationError(Exception):
    def __init__(self, errors: List[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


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
        parsed_plus = int(plus_ones if plus_ones not in (None, "") else 0)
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
    rsvp_status: str,
    plus_ones: object = 0,
    dietary_notes: str = "",
) -> Tuple[str, int, str]:
    errors: List[str] = []
    clean_status = (rsvp_status or "").strip().lower()
    if clean_status not in ("attending", "declined"):
        errors.append("יש לבחור 'מגיע' (attending) או 'לא מגיע' (declined).")

    parsed_plus = 0
    try:
        parsed_plus = int(plus_ones if plus_ones not in (None, "") else 0)
        if parsed_plus < 0 or parsed_plus > 10:
            errors.append("מספר המלווים חייב להיות בין 0 ל-10.")
    except (ValueError, TypeError):
        errors.append("מספר המלווים חייב להיות מספר שלם.")

    clean_notes = (dietary_notes or "").strip()
    if len(clean_notes) > 300:
        errors.append("הערות התזונה לא יכולות לעלות על 300 תווים.")

    if errors:
        raise GuestValidationError(errors)
    if clean_status == "declined":
        parsed_plus = 0
    return clean_status, parsed_plus, clean_notes

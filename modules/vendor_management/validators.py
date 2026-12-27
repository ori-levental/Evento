"""
Input validation rules for the standalone Vendor Management module.
Zero dependencies on other project modules.
"""

import math
import re
from typing import Any, List, Tuple

from .models import PAYMENT_STATUSES, VENDOR_CATEGORIES

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9\- ]{9,15}$")
MAX_NAME = 80
MAX_NOTES = 500


class VendorValidationError(ValueError):
    """Raised when vendor input data fails validation rules."""

    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def _parse_amount(raw: Any, label: str, errors: List[str]) -> float:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return 0.0
    if isinstance(raw, bool):
        errors.append(f"{label} חייב להיות מספר.")
        return 0.0
    try:
        raw_float = float(raw)
    except (TypeError, ValueError):
        errors.append(f"{label} חייב להיות מספר.")
        return 0.0
    if not math.isfinite(raw_float):
        errors.append(f"{label} חייב להיות מספר סופי ותקין.")
        return 0.0
    value = round(raw_float, 2)
    if value < 0:
        errors.append(f"{label} אינו יכול להיות שלילי.")
    return value


def validate_vendor_data(
    name: str,
    category: str,
    phone: str = "",
    email: str = "",
    notes: str = "",
    quoted_price: Any = 0,
    deposit: Any = 0,
    payment_status: str = "not_paid",
) -> Tuple[float, float]:
    """
    Validates vendor fields. Returns (quoted_price, deposit) as floats,
    or raises VendorValidationError with every problem found.
    """
    errors: List[str] = []
    name = (name or "").strip()
    phone = (phone or "").strip()
    email = (email or "").strip()

    if not name:
        errors.append("שם הספק הוא שדה חובה.")
    elif len(name) > MAX_NAME:
        errors.append(f"שם הספק יכול להכיל עד {MAX_NAME} תווים.")

    if category not in VENDOR_CATEGORIES:
        errors.append("קטגוריית הספק אינה תקינה.")

    if phone and not PHONE_RE.match(phone):
        errors.append("מספר הטלפון אינו תקין.")
    if email and not EMAIL_RE.match(email):
        errors.append("כתובת האימייל אינה תקינה.")

    if notes and len(notes) > MAX_NOTES:
        errors.append(f"ההערות יכולות להכיל עד {MAX_NOTES} תווים.")

    price = _parse_amount(quoted_price, "המחיר המוצע", errors)
    dep = _parse_amount(deposit, "המקדמה", errors)
    if price > 0 and dep > price:
        errors.append("המקדמה אינה יכולה להיות גבוהה מהמחיר המוצע.")

    if payment_status not in PAYMENT_STATUSES:
        errors.append("סטטוס התשלום אינו תקין.")

    if errors:
        raise VendorValidationError(errors)
    return price, dep

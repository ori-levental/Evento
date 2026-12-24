"""
Business logic for the standalone Vendor Management module.

Access control is injected: the service receives an `access_checker`
callable (event_id, user_id) -> "edit" | "view" | None, so this module
stays decoupled from Event Management and Collaboration.
"""

import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from .models import PAYMENT_STATUSES, VENDOR_CATEGORIES, Vendor
from .repository import VendorRepository
from .validators import VendorValidationError, validate_vendor_data

AccessChecker = Callable[[str, str], Optional[str]]


class VendorNotFoundError(Exception):
    """Raised when a requested vendor does not exist."""


class VendorPermissionError(Exception):
    """Raised when a user may not view or edit the vendors of an event."""


def _deny_all(event_id: str, user_id: str) -> Optional[str]:
    """Safe default: without an injected checker nobody gets access."""
    return None


class VendorManagementService:
    def __init__(
        self,
        repository: Optional[VendorRepository] = None,
        access_checker: Optional[AccessChecker] = None,
    ) -> None:
        self.repository = repository or VendorRepository()
        self.access_checker = access_checker or _deny_all

    # ---------- access ----------
    def _require(self, event_id: str, user_id: str, need: str) -> None:
        if not event_id or not str(event_id).strip():
            raise VendorValidationError(["מזהה אירוע (event_id) הוא שדה חובה."])
        if not user_id or not str(user_id).strip():
            raise VendorPermissionError("יש להתחבר כדי לנהל ספקים.")
        level = self.access_checker(event_id.strip(), user_id.strip().lower())
        if level is None:
            raise VendorPermissionError("אין לך הרשאה לאירוע זה.")
        if need == "edit" and level != "edit":
            raise VendorPermissionError("יש לך הרשאת צפייה בלבד – לא ניתן לערוך ספקים באירוע זה.")

    def _get_checked(self, vendor_id: str, user_id: str, need: str) -> Vendor:
        vendor = self.repository.get_by_id(vendor_id or "")
        if vendor is None:
            raise VendorNotFoundError("הספק המבוקש לא נמצא.")
        self._require(vendor.event_id, user_id, need)
        return vendor

    # ---------- commands ----------
    def add_vendor(self, event_id: str, user_id: str, **fields: Any) -> Vendor:
        self._require(event_id, user_id, "edit")
        data = self._normalized(fields)
        is_selected = data.pop("is_selected")
        price, deposit = validate_vendor_data(**data)
        now = datetime.utcnow()
        vendor = Vendor(
            vendor_id=str(uuid.uuid4()),
            event_id=event_id.strip(),
            created_by=user_id.strip().lower(),
            name=data["name"].strip(),
            category=data["category"],
            phone=data["phone"].strip(),
            email=data["email"].strip().lower(),
            notes=data["notes"].strip(),
            quoted_price=price,
            deposit=deposit,
            payment_status=data["payment_status"],
            is_selected=is_selected,
            created_at=now,
            updated_at=now,
        )
        return self.repository.save_vendor(vendor)

    def update_vendor(self, vendor_id: str, user_id: str, **changes: Any) -> Vendor:
        vendor = self._get_checked(vendor_id, user_id, "edit")
        merged: Dict[str, Any] = {
            "name": vendor.name, "category": vendor.category, "phone": vendor.phone,
            "email": vendor.email, "notes": vendor.notes,
            "quoted_price": vendor.quoted_price, "deposit": vendor.deposit,
            "payment_status": vendor.payment_status, "is_selected": vendor.is_selected,
        }
        merged.update({k: v for k, v in changes.items() if k in merged and v is not None})
        data = self._normalized(merged)
        is_selected = data.pop("is_selected")
        price, deposit = validate_vendor_data(**data)
        vendor.name = data["name"].strip()
        vendor.category = data["category"]
        vendor.phone = data["phone"].strip()
        vendor.email = data["email"].strip().lower()
        vendor.notes = data["notes"].strip()
        vendor.quoted_price = price
        vendor.deposit = deposit
        vendor.payment_status = data["payment_status"]
        vendor.is_selected = is_selected
        vendor.updated_at = datetime.utcnow()
        return self.repository.save_vendor(vendor)

    def delete_vendor(self, vendor_id: str, user_id: str) -> bool:
        self._get_checked(vendor_id, user_id, "edit")
        return self.repository.delete_vendor(vendor_id)

    # ---------- queries ----------
    def list_vendors(self, event_id: str, user_id: str, category: Optional[str] = None) -> List[Vendor]:
        self._require(event_id, user_id, "view")
        if category and category not in VENDOR_CATEGORIES:
            raise VendorValidationError(["קטגוריית הסינון אינה תקינה."])
        return self.repository.list_by_event(event_id.strip(), category or None)

    @staticmethod
    def summary(vendors: List[Vendor]) -> Dict[str, Any]:
        """Budget summary for a list of vendors (only selected vendors count toward costs)."""
        selected = [v for v in vendors if v.is_selected]
        total = round(sum(v.quoted_price for v in selected), 2)
        paid = round(sum(v.amount_paid for v in selected), 2)
        return {
            "vendor_count": len(vendors),
            "selected_count": len(selected),
            "total_quoted": total,
            "total_paid": paid,
            "balance_due": round(total - paid, 2),
            "by_status": {s: sum(1 for v in selected if v.payment_status == s) for s in PAYMENT_STATUSES},
        }

    @staticmethod
    def _parse_bool(raw: Any) -> bool:
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, (int, float)):
            return raw != 0
        if isinstance(raw, str):
            return raw.strip().lower() in ("1", "true", "yes", "on")
        return False

    @staticmethod
    def _normalized(fields: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "name": str(fields.get("name") or ""),
            "category": str(fields.get("category") or ""),
            "phone": str(fields.get("phone") or ""),
            "email": str(fields.get("email") or ""),
            "notes": str(fields.get("notes") or ""),
            "quoted_price": fields.get("quoted_price", 0),
            "deposit": fields.get("deposit", 0),
            "payment_status": str(fields.get("payment_status") or "not_paid"),
            "is_selected": VendorManagementService._parse_bool(fields.get("is_selected", False)),
        }

"""
JSON API for the standalone Vendor Management module (/api/vendors/*).
A pure routing function, used by the unified server in modules/user_accounts/web_server.py.
"""

import os
import sys
from http import HTTPStatus
from typing import Any, Dict, Optional, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from modules.vendor_management.models import Vendor
from modules.vendor_management.repository import SQLiteVendorRepository, VendorRepository
from modules.vendor_management.service import (
    AccessChecker,
    VendorManagementService,
    VendorNotFoundError,
    VendorPermissionError,
)
from modules.vendor_management.validators import VendorValidationError


def serialize_vendor(v: Vendor) -> Dict[str, Any]:
    return {
        "vendor_id": v.vendor_id,
        "event_id": v.event_id,
        "created_by": v.created_by,
        "name": v.name,
        "category": v.category,
        "phone": v.phone,
        "email": v.email,
        "notes": v.notes,
        "quoted_price": v.quoted_price,
        "deposit": v.deposit,
        "payment_status": v.payment_status,
        "is_selected": v.is_selected,
        "amount_paid": v.amount_paid,
        "balance_due": v.balance_due,
        "created_at": v.created_at.isoformat(),
        "updated_at": v.updated_at.isoformat(),
    }


class VendorManagementAppContext:
    def __init__(
        self,
        repository: Optional[VendorRepository] = None,
        access_checker: Optional[AccessChecker] = None,
    ) -> None:
        self.repository = repository or SQLiteVendorRepository("evento_vendors.db")
        self.service = VendorManagementService(self.repository, access_checker)


_FIELDS = ("name", "category", "phone", "email", "notes", "quoted_price", "deposit", "payment_status", "is_selected")


def handle_api_request(
    ctx: VendorManagementAppContext,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    body: Dict[str, Any],
    user_id: str = "",
) -> Tuple[int, Dict[str, Any]]:
    """Routes /api/vendors/* requests. `user_id` is the authenticated user's e-mail."""
    try:
        if method == "GET" and path == "/api/vendors":
            vendors = ctx.service.list_vendors(
                event_id=query_params.get("event_id", ""),
                user_id=user_id,
                category=query_params.get("category") or None,
            )
            return HTTPStatus.OK, {
                "ok": True,
                "vendors": [serialize_vendor(v) for v in vendors],
                "summary": ctx.service.summary(vendors),
            }

        if method == "POST" and path == "/api/vendors/create":
            vendor = ctx.service.add_vendor(
                event_id=body.get("event_id", ""),
                user_id=user_id,
                **{k: body.get(k) for k in _FIELDS if k in body},
            )
            return HTTPStatus.CREATED, {
                "ok": True,
                "message": "הספק נוסף בהצלחה!",
                "vendor": serialize_vendor(vendor),
            }

        if method == "POST" and path == "/api/vendors/update":
            vendor = ctx.service.update_vendor(
                vendor_id=body.get("vendor_id", ""),
                user_id=user_id,
                **{k: body.get(k) for k in _FIELDS if k in body},
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "פרטי הספק עודכנו.",
                "vendor": serialize_vendor(vendor),
            }

        if method == "POST" and path == "/api/vendors/delete":
            ctx.service.delete_vendor(vendor_id=body.get("vendor_id", ""), user_id=user_id)
            return HTTPStatus.OK, {"ok": True, "message": "הספק נמחק."}

        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}

    except VendorValidationError as exc:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "; ".join(exc.errors), "errors": exc.errors}
    except VendorNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": str(exc)}
    except VendorPermissionError as exc:
        status = HTTPStatus.UNAUTHORIZED if not user_id else HTTPStatus.FORBIDDEN
        return status, {"ok": False, "error": str(exc)}

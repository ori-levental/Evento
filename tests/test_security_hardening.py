"""
Security regression tests covering Critical & High hardening fixes (AB#439):
- C1: Mandatory auth, identity binding, and ownership enforcement on /api/events/* & /api/collaboration/*
- C2: EVENTO_DEV_OUTBOX defaults to false and blocks both /api/auth/dev-emails & /api/collaboration/dev-emails
- C4: Public /api/rsvp and /api/rsvp/open strip internal event_id and organizer created_by PII
- H3: XLSX importer caps column indices (prevents ZZZZZZ1 unbounded cell allocation)
- H5: Vendor validators reject NaN / Infinity amounts
- H6: Password length cap (128 chars) prevents PBKDF2 CPU DoS
"""

import io
import os
import unittest
import zipfile
from http import HTTPStatus

from modules.ai_assistant.repository import AIRepository
from modules.event_collaboration.repository import CollaborationRepository
from modules.event_management.repository import EventRepository
from modules.guest_management.importer import parse_guest_spreadsheet
from modules.guest_management.repository import GuestRepository
from modules.task_management.repository import TaskRepository
from modules.user_accounts.repository import UserRepository
from modules.user_accounts.service import AuthenticationError
from modules.user_accounts.validators import validate_password_strength
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request
from modules.vendor_management.repository import VendorRepository
from modules.vendor_management.validators import VendorValidationError, validate_vendor_data


class TestSecurityHardening(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = UserAccountsAppContext(
            repository=UserRepository(),
            event_repository=EventRepository(),
            collaboration_repository=CollaborationRepository(),
            vendor_repository=VendorRepository(),
            ai_repository=AIRepository(),
            guest_repository=GuestRepository(),
            task_repository=TaskRepository(),
        )
        self.owner_email = "owner.sec@example.com"
        self.attacker_email = "attacker.sec@example.com"
        self.pw = "SecurePass1!"

        for email, fn in ((self.owner_email, "Owner"), (self.attacker_email, "Attacker")):
            handle_api_request(
                self.ctx,
                "POST",
                "/api/auth/register",
                {
                    "first_name": fn,
                    "last_name": "User",
                    "email": email,
                    "password": self.pw,
                    "confirm_password": self.pw,
                },
            )

        _, owner_login = handle_api_request(
            self.ctx, "POST", "/api/auth/login", {"email": self.owner_email, "password": self.pw}
        )
        _, attacker_login = handle_api_request(
            self.ctx, "POST", "/api/auth/login", {"email": self.attacker_email, "password": self.pw}
        )
        self.owner_token = owner_login["session_token"]
        self.attacker_token = attacker_login["session_token"]

        status, ev_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {
                "name": "Private Gala",
                "event_type": "Wedding",
                "event_date": "2027-07-01",
                "expected_attendees": 100,
            },
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.event = ev_res["event"]
        self.event_id = self.event["event_id"]

    def test_c1_unauthenticated_events_and_collab_rejected_401(self) -> None:
        for method, path, body, qs in (
            ("GET", "/api/events", {}, {"organizer_id": self.owner_email}),
            ("POST", "/api/events/create", {"organizer_id": self.owner_email, "name": "X", "event_type": "Party", "event_date": "2027-01-01", "expected_attendees": 10}, {}),
            ("POST", "/api/collaboration/add", {"event_id": self.event_id, "owner_organizer_id": self.owner_email, "collaborator_email": self.attacker_email, "role": "co_organizer"}, {}),
            ("GET", "/api/collaboration/list", {}, {"event_id": self.event_id}),
        ):
            status, payload = handle_api_request(self.ctx, method, path, body, auth_token=None, query_params=qs)
            self.assertEqual(status, HTTPStatus.UNAUTHORIZED, f"Expected 401 on {method} {path}, got {status}: {payload}")

    def test_c1_attacker_cannot_spoof_organizer_or_self_promote_collaborator(self) -> None:
        # Attacker passes owner_email in query_params -> gateway MUST overwrite with attacker_email
        status, payload = handle_api_request(
            self.ctx,
            "GET",
            "/api/events",
            {},
            auth_token=self.attacker_token,
            query_params={"organizer_id": self.owner_email},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(payload["events"], [])

        # Attacker tries to add themselves as co_organizer on owner's event -> 403
        status, payload = handle_api_request(
            self.ctx,
            "POST",
            "/api/collaboration/add",
            {
                "event_id": self.event_id,
                "owner_organizer_id": self.owner_email,
                "collaborator_email": self.attacker_email,
                "role": "co_organizer",
            },
            auth_token=self.attacker_token,
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

        # Attacker tries to list collaborators of owner's event -> 403
        status, _ = handle_api_request(
            self.ctx,
            "GET",
            "/api/collaboration/list",
            {},
            auth_token=self.attacker_token,
            query_params={"event_id": self.event_id},
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

    def test_c2_dev_outbox_defaults_disabled_and_blocks_both_endpoints(self) -> None:
        prev = os.environ.pop("EVENTO_DEV_OUTBOX", None)
        try:
            s1, _ = handle_api_request(self.ctx, "GET", "/api/auth/dev-emails", {})
            s2, _ = handle_api_request(self.ctx, "GET", "/api/collaboration/dev-emails", {})
            self.assertEqual(s1, HTTPStatus.FORBIDDEN)
            self.assertEqual(s2, HTTPStatus.FORBIDDEN)
        finally:
            if prev is not None:
                os.environ["EVENTO_DEV_OUTBOX"] = prev

    def test_c4_public_rsvp_endpoints_strip_internal_ids_and_organizer_pii(self) -> None:
        open_token = self.event["public_rsvp_token"]
        st_get, res_get = handle_api_request(
            self.ctx, "GET", "/api/rsvp/open", {}, query_params={"token": open_token}
        )
        self.assertEqual(st_get, HTTPStatus.OK)
        self.assertNotIn("event_id", res_get["event"])

        st_post, res_post = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/open",
            {"token": open_token, "name": "Public Guest", "phone": "050-1112233", "attending_count": 1},
        )
        self.assertEqual(st_post, HTTPStatus.CREATED)
        self.assertNotIn("event_id", res_post["event"])
        self.assertNotIn("created_by", res_post["guest"])
        self.assertNotIn("event_id", res_post["guest"])

        guest_token = res_post["guest"]["rsvp_token"]
        st_rsvp, res_rsvp = handle_api_request(
            self.ctx, "GET", "/api/rsvp", {}, query_params={"token": guest_token}
        )
        self.assertEqual(st_rsvp, HTTPStatus.OK)
        self.assertNotIn("created_by", res_rsvp["guest"])
        self.assertNotIn("event_id", res_rsvp["guest"])

    def test_h3_xlsx_huge_column_reference_does_not_oom(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr(
                "xl/worksheets/sheet1.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                '<sheetData>'
                '<row r="1"><c r="A1" t="inlineStr"><is><t>name</t></is></c>'
                '<c r="B1" t="inlineStr"><is><t>email</t></is></c>'
                '<c r="ZZZZZZ1" t="inlineStr"><is><t>evil</t></is></c></row>'
                '<row r="2"><c r="A2" t="inlineStr"><is><t>Dan</t></is></c>'
                '<c r="B2" t="inlineStr"><is><t>dan@example.com</t></is></c></row>'
                '</sheetData></worksheet>',
            )
        rows = parse_guest_spreadsheet("guests.xlsx", buf.getvalue())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1]["name"], "Dan")

    def test_h5_vendor_rejects_nan_and_infinity(self) -> None:
        with self.assertRaises(VendorValidationError):
            validate_vendor_data("Bad Vendor", "Catering", quoted_price="NaN")
        with self.assertRaises(VendorValidationError):
            validate_vendor_data("Bad Vendor", "Catering", quoted_price="Infinity")
        with self.assertRaises(VendorValidationError):
            validate_vendor_data("Bad Vendor", "Catering", quoted_price=100, deposit="NaN")

    def test_h6_oversized_password_rejected_on_register_and_login(self) -> None:
        oversized_input = "A1!" + ("x" * 200)
        errors = validate_password_strength(oversized_input, oversized_input)
        self.assertTrue(any("128" in err for err in errors))
        with self.assertRaises(AuthenticationError):
            self.ctx.account_service.login(self.owner_email, oversized_input)


if __name__ == "__main__":
    unittest.main()

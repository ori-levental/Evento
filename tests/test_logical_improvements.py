"""
Unit & Unified API tests for Stage 5 logical integrity & security improvements:
1. Email change automatically migrates event ownership & collaboration links.
2. Cascading delete removes dependent vendors, guests, tasks, collaborators, and AI history
   when an event or user account is deleted.
3. GET /api/events/detail returns accurate `access_level` (owner / co_organizer / viewer).
4. Duplicate guest prevention by email (case-insensitive) and normalized phone per event.
5. Production security flag EVENTO_DEV_OUTBOX=false hides dev outbox & verification codes.
"""

import os
import re
import unittest
from http import HTTPStatus

from modules.ai_assistant.repository import AIRepository
from modules.event_collaboration.repository import CollaborationRepository
from modules.event_management.repository import EventRepository
from modules.guest_management.repository import GuestRepository
from modules.task_management.repository import TaskRepository
from modules.user_accounts.repository import UserRepository
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request
from modules.vendor_management.repository import VendorRepository


def _extract_code(ctx: UserAccountsAppContext) -> str:
    body = ctx.sent_emails[-1]["body"]
    match = re.search(r"\b(\d{6})\b", body)
    assert match is not None, f"6-digit code not found in email body: {body}"
    return match.group(1)


class TestLogicalImprovements(unittest.TestCase):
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
        self.owner_token = self._register_and_login("Owner", "One", "owner@example.com")
        self.co_token = self._register_and_login("Co", "Org", "co@example.com")
        self.viewer_token = self._register_and_login("View", "Only", "viewer@example.com")

        status, created = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {
                "name": "חתונת דוגמה",
                "event_type": "Wedding",
                "event_date": "2027-08-15",
                "expected_attendees": 120,
            },
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.event_id = created["event"]["event_id"]

    def _register_and_login(self, first: str, last: str, email: str) -> str:
        s_reg, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/register",
            {
                "first_name": first,
                "last_name": last,
                "email": email,
                "password": "Password1!",
                "confirm_password": "Password1!",
            },
        )
        self.assertEqual(s_reg, HTTPStatus.CREATED)
        s_log, payload = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/login",
            {"email": email, "password": "Password1!"},
        )
        self.assertEqual(s_log, HTTPStatus.OK)
        return payload["session_token"]

    def test_change_email_preserves_event_ownership_and_collaboration(self) -> None:
        # Share event with co@example.com before owner changes email
        s_add, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/collaboration/add",
            {"event_id": self.event_id, "collaborator_email": "co@example.com", "role": "co_organizer"},
            auth_token=self.owner_token,
        )
        self.assertEqual(s_add, HTTPStatus.CREATED)

        # Owner requests code and changes email to owner.new@example.com
        s_req, _ = handle_api_request(self.ctx, "POST", "/api/auth/credentials/request-code", {}, auth_token=self.owner_token)
        self.assertEqual(s_req, HTTPStatus.OK)
        code = _extract_code(self.ctx)
        s_chg, chg = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/credentials/change-email",
            {"code": code, "new_email": "owner.new@example.com"},
            auth_token=self.owner_token,
        )
        self.assertEqual(s_chg, HTTPStatus.OK)
        self.assertEqual(chg["user"]["email"], "owner.new@example.com")

        # Owner still owns the event under the new email
        s_list, listed = handle_api_request(self.ctx, "GET", "/api/events", {}, auth_token=self.owner_token)
        self.assertEqual(s_list, HTTPStatus.OK)
        self.assertEqual(len(listed["events"]), 1)
        self.assertEqual(listed["events"][0]["organizer_id"], "owner.new@example.com")

        # Co-organizer changes email too and still sees the shared event
        handle_api_request(self.ctx, "POST", "/api/auth/credentials/request-code", {}, auth_token=self.co_token)
        co_code = _extract_code(self.ctx)
        s_co_chg, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/credentials/change-email",
            {"code": co_code, "new_email": "co.new@example.com"},
            auth_token=self.co_token,
        )
        self.assertEqual(s_co_chg, HTTPStatus.OK)

        s_shared, shared = handle_api_request(
            self.ctx, "GET", "/api/collaboration/shared-with-me", {}, auth_token=self.co_token
        )
        self.assertEqual(s_shared, HTTPStatus.OK)
        self.assertEqual(len(shared["shared_events"]), 1)
        self.assertEqual(shared["shared_events"][0]["owner_organizer_id"], "owner.new@example.com")
        self.assertEqual(shared["shared_events"][0]["collaborator_email"], "co.new@example.com")

    def test_cascading_delete_on_event_removes_all_dependent_records(self) -> None:
        # Populate dependent data across all 5 child modules
        handle_api_request(
            self.ctx, "POST", "/api/collaboration/add",
            {"event_id": self.event_id, "collaborator_email": "viewer@example.com", "role": "viewer"},
            auth_token=self.owner_token,
        )
        handle_api_request(
            self.ctx, "POST", "/api/vendors/create",
            {"event_id": self.event_id, "name": "אולם הגן", "category": "Venue", "phone": "050-1112222"},
            auth_token=self.owner_token,
        )
        handle_api_request(
            self.ctx, "POST", "/api/guests/create",
            {"event_id": self.event_id, "name": "דוד כהן", "email": "david@example.com"},
            auth_token=self.owner_token,
        )
        handle_api_request(
            self.ctx, "POST", "/api/tasks/create",
            {"event_id": self.event_id, "title": "סגירת תפריט"},
            auth_token=self.owner_token,
        )
        handle_api_request(
            self.ctx, "POST", "/api/ai/recommendations",
            {"event_id": self.event_id, "focus": "tasks"},
            auth_token=self.owner_token,
        )

        # Delete the event
        s_del, _ = handle_api_request(
            self.ctx, "POST", "/api/events/delete", {"event_id": self.event_id}, auth_token=self.owner_token
        )
        self.assertEqual(s_del, HTTPStatus.OK)

        # Verify 0 orphan records remain across every module
        self.assertEqual(self.ctx.vendor_ctx.repository.list_by_event(self.event_id), [])
        self.assertEqual(self.ctx.guest_ctx.repository.list_by_event(self.event_id), [])
        self.assertEqual(self.ctx.task_ctx.repository.list_by_event(self.event_id), [])
        self.assertEqual(self.ctx.collab_ctx.repository.list_by_event(self.event_id), [])
        self.assertEqual(self.ctx.ai_ctx.repository.list_by_event(self.event_id), [])

    def test_cascading_delete_on_account_removes_owned_events_and_collab_links(self) -> None:
        handle_api_request(
            self.ctx, "POST", "/api/guests/create",
            {"event_id": self.event_id, "name": "אורח ראשון", "email": "g1@example.com"},
            auth_token=self.owner_token,
        )
        handle_api_request(self.ctx, "POST", "/api/auth/credentials/request-code", {}, auth_token=self.owner_token)
        code = _extract_code(self.ctx)
        s_del, _ = handle_api_request(
            self.ctx, "POST", "/api/auth/credentials/delete-account", {"code": code}, auth_token=self.owner_token
        )
        self.assertEqual(s_del, HTTPStatus.OK)
        self.assertIsNone(self.ctx.event_ctx.repository.get_by_id(self.event_id))
        self.assertEqual(self.ctx.guest_ctx.repository.list_by_event(self.event_id), [])

    def test_event_detail_returns_accurate_access_level_per_role(self) -> None:
        handle_api_request(
            self.ctx, "POST", "/api/collaboration/add",
            {"event_id": self.event_id, "collaborator_email": "co@example.com", "role": "co_organizer"},
            auth_token=self.owner_token,
        )
        handle_api_request(
            self.ctx, "POST", "/api/collaboration/add",
            {"event_id": self.event_id, "collaborator_email": "viewer@example.com", "role": "viewer"},
            auth_token=self.owner_token,
        )

        _, owner_det = handle_api_request(
            self.ctx, "GET", "/api/events/detail", {}, auth_token=self.owner_token, query_params={"event_id": self.event_id}
        )
        _, co_det = handle_api_request(
            self.ctx, "GET", "/api/events/detail", {}, auth_token=self.co_token, query_params={"event_id": self.event_id}
        )
        _, viewer_det = handle_api_request(
            self.ctx, "GET", "/api/events/detail", {}, auth_token=self.viewer_token, query_params={"event_id": self.event_id}
        )
        self.assertEqual(owner_det["access_level"], "owner")
        self.assertEqual(co_det["access_level"], "co_organizer")
        self.assertEqual(viewer_det["access_level"], "viewer")

    def test_duplicate_guest_prevention_by_email_and_normalized_phone(self) -> None:
        s1, g1 = handle_api_request(
            self.ctx, "POST", "/api/guests/create",
            {"event_id": self.event_id, "name": "שרה לוי", "email": "Sara@Example.com", "phone": "052-9998877"},
            auth_token=self.owner_token,
        )
        self.assertEqual(s1, HTTPStatus.CREATED)

        # Duplicate email (case-insensitive) -> 400
        s_dup_email, _ = handle_api_request(
            self.ctx, "POST", "/api/guests/create",
            {"event_id": self.event_id, "name": "שרה כפולה", "email": "sara@example.com"},
            auth_token=self.owner_token,
        )
        self.assertEqual(s_dup_email, HTTPStatus.BAD_REQUEST)

        # Duplicate normalized phone (no hyphen) -> 400
        s_dup_phone, _ = handle_api_request(
            self.ctx, "POST", "/api/guests/create",
            {"event_id": self.event_id, "name": "אורח טלפון כפול", "phone": "0529998877"},
            auth_token=self.owner_token,
        )
        self.assertEqual(s_dup_phone, HTTPStatus.BAD_REQUEST)

        # Updating the same guest with their own email/phone still succeeds
        s_upd, _ = handle_api_request(
            self.ctx, "POST", "/api/guests/update",
            {"guest_id": g1["guest"]["guest_id"], "rsvp_status": "attending", "plus_ones": 2},
            auth_token=self.owner_token,
        )
        self.assertEqual(s_upd, HTTPStatus.OK)

    def test_dev_outbox_disabled_in_production_hides_codes(self) -> None:
        prev = os.environ.get("EVENTO_DEV_OUTBOX")
        os.environ["EVENTO_DEV_OUTBOX"] = "false"
        try:
            s_outbox, outbox_payload = handle_api_request(self.ctx, "GET", "/api/auth/dev-emails", {})
            self.assertEqual(s_outbox, HTTPStatus.FORBIDDEN)
            self.assertFalse(outbox_payload["ok"])

            s_forgot, forgot_payload = handle_api_request(
                self.ctx, "POST", "/api/auth/forgot-password/request", {"email": "owner@example.com"}
            )
            self.assertEqual(s_forgot, HTTPStatus.OK)
            self.assertIsNone(forgot_payload["latest_email"])
        finally:
            if prev is None:
                os.environ.pop("EVENTO_DEV_OUTBOX", None)
            else:
                os.environ["EVENTO_DEV_OUTBOX"] = prev


if __name__ == "__main__":
    unittest.main()

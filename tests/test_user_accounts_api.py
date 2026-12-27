"""
Unit tests for the standalone User Accounts HTTP/JSON API (web_server.py).
Uses Israel Israeli persona.
"""

import os
import sys
import unittest
from http import HTTPStatus

# Ensure the project root is in sys.path when running this test file directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.event_collaboration.repository import SQLiteCollaborationRepository
from modules.event_management.repository import SQLiteEventRepository
from modules.user_accounts.repository import SQLiteUserRepository
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request


class TestUserAccountsWebAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = UserAccountsAppContext(
            repository=SQLiteUserRepository(":memory:"),
            event_repository=SQLiteEventRepository(":memory:"),
            collaboration_repository=SQLiteCollaborationRepository(":memory:"),
        )

    def test_full_api_workflow_register_login_direct_name_update_and_two_step_email_change(self) -> None:
        # 1. Register Israel Israeli
        status, res = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/register",
            {
                "first_name": "Israel",
                "last_name": "Israeli",
                "email": "israel.israeli@example.com",
                "password": "StrongPassword1!",
                "confirm_password": "StrongPassword1!",
            },
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.assertTrue(res["ok"])

        # 2. Login via email & password
        status, login_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/login",
            {
                "email": "israel.israeli@example.com",
                "password": "StrongPassword1!",
            },
        )
        self.assertEqual(status, HTTPStatus.OK)
        token = login_res["session_token"]

        # 3. Direct Name Update (no verification code required!)
        status, name_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/profile/update-name",
            {
                "first_name": "Yisrael",
                "last_name": "Yisraeli",
            },
            auth_token=token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(name_res["user"]["first_name"], "Yisrael")
        self.assertEqual(name_res["user"]["last_name"], "Yisraeli")

        # 4. Two-step Email Change: Step 1a -> Request code
        status, code_res = handle_api_request(
            self.ctx, "POST", "/api/auth/credentials/request-code", {}, auth_token=token
        )
        self.assertEqual(status, HTTPStatus.OK)
        email_body = (code_res.get("latest_email") or self.ctx.sent_emails[-1])["body"]
        code = [word for word in email_body.split() if word.isdigit() and len(word) == 6][0]

        # Step 1b -> Verify code before moving to clean page
        status, verify_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/credentials/verify-code",
            {"code": code},
            auth_token=token,
        )
        self.assertEqual(status, HTTPStatus.OK)

        # Step 2 -> Clean Email Update Page submits new email
        status, email_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/credentials/change-email",
            {"code": code, "new_email": "yisrael.new@example.com"},
            auth_token=token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(email_res["user"]["email"], "yisrael.new@example.com")

        # 5. Unified Events API via authenticated session (Epic 2 inside Unified Server)
        status, create_ev_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {
                "name": "Israel Israeli's Wedding",
                "event_type": "Wedding",
                "event_date": "2027-05-20",
                "expected_attendees": 250,
            },
            auth_token=token,
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.assertEqual(create_ev_res["event"]["organizer_id"], "yisrael.new@example.com")

        status, list_ev_res = handle_api_request(
            self.ctx,
            "GET",
            "/api/events",
            {},
            auth_token=token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(list_ev_res["events"]), 1)
        created_event_id = create_ev_res["event"]["event_id"]

        # 6. Unified Collaboration API (Epic 10 inside Unified Server)
        status, add_collab_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/collaboration/add",
            {
                "event_id": created_event_id,
                "collaborator_email": "dana.israeli@example.com",
                "role": "co_organizer",
            },
            auth_token=token,
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.assertEqual(add_collab_res["collaborator"]["owner_organizer_id"], "yisrael.new@example.com")

        status, list_collab_res = handle_api_request(
            self.ctx,
            "GET",
            "/api/collaboration/list",
            {},
            auth_token=token,
            query_params={"event_id": created_event_id},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(list_collab_res["collaborators"]), 1)

        # 7. Logout
        status, logout_res = handle_api_request(
            self.ctx, "POST", "/api/auth/logout", {}, auth_token=token
        )
        self.assertEqual(status, HTTPStatus.OK)


if __name__ == "__main__":
    unittest.main()

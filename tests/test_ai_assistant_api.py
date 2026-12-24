"""
End-to-end API tests for Module 5 (Context-Aware AI Planning Assistant)
through the unified gateway in modules/user_accounts/web_server.py.
"""

import secrets
import unittest
from datetime import date, timedelta
from http import HTTPStatus

from modules.ai_assistant.repository import AIRepository
from modules.event_collaboration.repository import CollaborationRepository
from modules.event_management.repository import EventRepository
from modules.user_accounts.repository import UserRepository
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request
from modules.vendor_management.repository import VendorRepository


def _strong_password() -> str:
    return f"Evt{secrets.token_hex(4)}!9A"


class TestAIAssistantUnifiedAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = UserAccountsAppContext(
            repository=UserRepository(),
            event_repository=EventRepository(),
            collaboration_repository=CollaborationRepository(),
            vendor_repository=VendorRepository(),
            ai_repository=AIRepository(),
        )
        # Ensure deterministic offline mode in API tests even if host has an API key set
        self.ctx.ai_ctx.service.llm_client = lambda prompt, ctx, hist: None

        self.owner_token = self._register_and_login("Israel", "Israeli", "israel.israeli@example.com")
        self.viewer_token = self._register_and_login("Moshe", "Viewer", "moshe.viewer@example.com")
        self.stranger_token = self._register_and_login("Avi", "Stranger", "avi.stranger@example.com")

        event_day = (date.today() + timedelta(days=45)).isoformat()
        status, ev_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {
                "name": "יום הולדת 30 לישראל",
                "event_type": "Birthday",
                "event_date": event_day,
                "expected_attendees": 60,
            },
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.event_id = ev_res["event"]["event_id"]

        # Share with viewer
        status, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/collaboration/add",
            {
                "event_id": self.event_id,
                "collaborator_email": "moshe.viewer@example.com",
                "role": "viewer",
            },
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.CREATED)

        # Add one vendor so AI context includes live vendor & budget data
        status, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/vendors/create",
            {
                "event_id": self.event_id,
                "name": "קייטרינג השף",
                "category": "Catering",
                "phone": "050-1234567",
                "quoted_price": 8000,
                "deposit": 2000,
                "payment_status": "deposit_paid",
                "is_selected": True,
            },
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.CREATED)

    def _register_and_login(self, first_name: str, last_name: str, email: str) -> str:
        pw = _strong_password()
        status, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/register",
            {
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "password": pw,
                "confirm_password": pw,
            },
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        status, res = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/login",
            {"email": email, "password": pw},
        )
        self.assertEqual(status, HTTPStatus.OK)
        return res["session_token"]

    def test_full_ai_workflow_history_chat_recommendations_and_clear(self) -> None:
        # 1. Empty history returns live event + vendor context
        status, hist = handle_api_request(
            self.ctx, "GET", "/api/ai/history", {},
            auth_token=self.owner_token, query_params={"event_id": self.event_id},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(hist["messages"], [])
        self.assertEqual(hist["context"]["vendor_count"], 1)
        self.assertEqual(hist["context"]["balance_due"], 6000.0)

        # 2. Chat about budget references live vendor numbers
        status, chat = handle_api_request(
            self.ctx, "POST", "/api/ai/chat",
            {"event_id": self.event_id, "message": "איך נראה התקציב שלי?"},
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIn("8,000", chat["assistant_message"]["content"])
        self.assertIn("6,000", chat["assistant_message"]["content"])

        # 3. Quick recommendations endpoint
        status, rec = handle_api_request(
            self.ctx, "POST", "/api/ai/recommendations",
            {"event_id": self.event_id, "focus": "vendors"},
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIn("אולם / מקום", rec["assistant_message"]["content"])
        self.assertIn("vendors", rec["recommendations"])

        # 4. History now contains 3 messages (user + assistant + recommendations)
        status, hist2 = handle_api_request(
            self.ctx, "GET", "/api/ai/history", {},
            auth_token=self.owner_token, query_params={"event_id": self.event_id},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(hist2["messages"]), 3)

        # 5. Clear history by owner succeeds
        status, cleared = handle_api_request(
            self.ctx, "POST", "/api/ai/clear",
            {"event_id": self.event_id},
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(cleared["deleted_count"], 3)

    def test_permissions_and_validation_status_codes(self) -> None:
        # Anonymous -> 401
        status, _ = handle_api_request(
            self.ctx, "GET", "/api/ai/history", {},
            query_params={"event_id": self.event_id},
        )
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

        # Stranger -> 403
        status, _ = handle_api_request(
            self.ctx, "POST", "/api/ai/chat",
            {"event_id": self.event_id, "message": "שלום"},
            auth_token=self.stranger_token,
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

        # Viewer can chat -> 200, but cannot clear -> 403
        status, _ = handle_api_request(
            self.ctx, "POST", "/api/ai/chat",
            {"event_id": self.event_id, "message": "מה חסר לאירוע?"},
            auth_token=self.viewer_token,
        )
        self.assertEqual(status, HTTPStatus.OK)

        status, _ = handle_api_request(
            self.ctx, "POST", "/api/ai/clear",
            {"event_id": self.event_id},
            auth_token=self.viewer_token,
        )
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

        # Empty message -> 400
        status, _ = handle_api_request(
            self.ctx, "POST", "/api/ai/chat",
            {"event_id": self.event_id, "message": ""},
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)

        # Off-topic abuse -> blocked politely with 200 & context_engine
        status, off_res = handle_api_request(
            self.ctx, "POST", "/api/ai/chat",
            {"event_id": self.event_id, "message": "כמה זה 20 כפול 20?"},
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertIn("אך ורק בתכנון וניהול האירוע", off_res["assistant_message"]["content"])

        # Rate limit exceeded -> 429 Too Many Requests
        self.ctx.ai_ctx.service.max_requests_per_window = 1
        status, _ = handle_api_request(
            self.ctx, "POST", "/api/ai/chat",
            {"event_id": self.event_id, "message": "עוד שאלה על האירוע"},
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.TOO_MANY_REQUESTS)


if __name__ == "__main__":
    unittest.main()

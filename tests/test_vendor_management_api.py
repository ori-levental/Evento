"""
End-to-end API tests for Vendor Management through the unified gateway
(/api/auth + /api/events + /api/collaboration + /api/vendors).
Also covers the regression where collaborators could not open a shared event.
"""

import os
import sys
import unittest
from http import HTTPStatus

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.event_collaboration.repository import SQLiteCollaborationRepository
from modules.event_management.repository import SQLiteEventRepository
from modules.user_accounts.repository import SQLiteUserRepository
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request
from modules.vendor_management.repository import SQLiteVendorRepository

PASSWORD = "Passw0rd!"


class TestVendorManagementUnifiedAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = UserAccountsAppContext(
            repository=SQLiteUserRepository(":memory:"),
            event_repository=SQLiteEventRepository(":memory:"),
            collaboration_repository=SQLiteCollaborationRepository(":memory:"),
            vendor_repository=SQLiteVendorRepository(":memory:"),
        )
        self.owner = self._register("israel.israeli@example.com")
        self.co = self._register("dana.israeli@example.com")
        self.viewer = self._register("moshe.viewer@example.com")
        self.stranger = self._register("stranger@example.com")
        status, res = self._call("POST", "/api/events/create", self.owner, body={
            "name": "Israel Israeli's Wedding", "event_type": "Wedding",
            "event_date": "2027-05-20", "expected_attendees": 250,
        })
        self.assertEqual(status, HTTPStatus.CREATED)
        self.event_id = res["event"]["event_id"]
        for email, role in (("dana.israeli@example.com", "co_organizer"), ("moshe.viewer@example.com", "viewer")):
            status, _ = self._call("POST", "/api/collaboration/add", self.owner, body={
                "event_id": self.event_id, "collaborator_email": email, "role": role,
            })
            self.assertEqual(status, HTTPStatus.CREATED)

    def _register(self, email: str) -> str:
        handle_api_request(self.ctx, "POST", "/api/auth/register", {
            "first_name": "Test", "last_name": "User", "email": email,
            "password": PASSWORD, "confirm_password": PASSWORD,
        })
        _, res = handle_api_request(self.ctx, "POST", "/api/auth/login", {"email": email, "password": PASSWORD})
        return res["session_token"]

    def _call(self, method, path, token, body=None, query=None):
        return handle_api_request(self.ctx, method, path, dict(body or {}), token, dict(query or {}))

    def _create_vendor(self, token, **extra):
        body = {"event_id": self.event_id, "name": "Chef Catering", "category": "Catering",
                "phone": "050-1234567", "quoted_price": 30000, "deposit": 5000}
        body.update(extra)
        return self._call("POST", "/api/vendors/create", token, body=body)

    def test_full_vendor_workflow_for_owner(self) -> None:
        status, res = self._create_vendor(self.owner)
        self.assertEqual(status, HTTPStatus.CREATED)
        vendor_id = res["vendor"]["vendor_id"]

        status, res = self._call("POST", "/api/vendors/update", self.owner,
                                 body={"vendor_id": vendor_id, "payment_status": "deposit_paid"})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(res["vendor"]["balance_due"], 25000.0)

        status, res = self._call("GET", "/api/vendors", self.owner, query={"event_id": self.event_id})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(res["summary"]["total_paid"], 0.0)
        self.assertEqual(res["summary"]["total_quoted"], 0.0)
        self.assertEqual(len(res["vendors"]), 1)

        # Select the vendor -> now its costs count in the budget summary
        status, res = self._call("POST", "/api/vendors/update", self.owner,
                                 body={"vendor_id": vendor_id, "is_selected": True})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertTrue(res["vendor"]["is_selected"])

        status, res = self._call("GET", "/api/vendors", self.owner, query={"event_id": self.event_id})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(res["summary"]["total_paid"], 5000.0)
        self.assertEqual(res["summary"]["total_quoted"], 30000.0)

        status, _ = self._call("POST", "/api/vendors/delete", self.owner, body={"vendor_id": vendor_id})
        self.assertEqual(status, HTTPStatus.OK)
        _, res = self._call("GET", "/api/vendors", self.owner, query={"event_id": self.event_id})
        self.assertEqual(res["vendors"], [])

    def test_permissions_by_role(self) -> None:
        status, res = self._create_vendor(self.co)
        self.assertEqual(status, HTTPStatus.CREATED)  # co-organizer may edit
        vendor_id = res["vendor"]["vendor_id"]

        status, res = self._call("GET", "/api/vendors", self.viewer, query={"event_id": self.event_id})
        self.assertEqual(status, HTTPStatus.OK)  # viewer may read
        status, _ = self._call("POST", "/api/vendors/delete", self.viewer, body={"vendor_id": vendor_id})
        self.assertEqual(status, HTTPStatus.FORBIDDEN)  # ...but not delete

        status, _ = self._call("GET", "/api/vendors", self.stranger, query={"event_id": self.event_id})
        self.assertEqual(status, HTTPStatus.FORBIDDEN)

        status, _ = self._call("GET", "/api/vendors", "", query={"event_id": self.event_id})
        self.assertEqual(status, HTTPStatus.UNAUTHORIZED)

    def test_validation_errors_return_400(self) -> None:
        status, res = self._create_vendor(self.owner, name="", category="InvalidCat")
        self.assertEqual(status, HTTPStatus.BAD_REQUEST)
        self.assertGreaterEqual(len(res["errors"]), 2)

    def test_create_vendor_without_contact_succeeds(self) -> None:
        status, res = self._create_vendor(self.owner, name="Quote Vendor", phone="", email="")
        self.assertEqual(status, HTTPStatus.CREATED)
        self.assertFalse(res["vendor"]["is_selected"])

    def test_category_filter(self) -> None:
        self._create_vendor(self.owner, name="Hall", category="Venue")
        self._create_vendor(self.owner, name="DJ", category="Music")
        _, res = self._call("GET", "/api/vendors", self.owner,
                            query={"event_id": self.event_id, "category": "Music"})
        self.assertEqual([v["name"] for v in res["vendors"]], ["DJ"])

    def test_collaborator_can_open_shared_event_detail(self) -> None:
        """Regression: the gateway used to call a missing repository method and crash."""
        status, res = self._call("GET", "/api/events/detail", self.co, query={"event_id": self.event_id})
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(res["event"]["event_id"], self.event_id)


if __name__ == "__main__":
    unittest.main()

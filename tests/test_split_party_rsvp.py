"""
Unit & API tests for Split-Party RSVP & Per-Invitation Max Guests (finite or unlimited ∞):
- Manager sets max_guests (positive int or None for unlimited).
- Guest submits split attending_count / maybe_count / declined_count (each >= 0).
- Partial responses (sum < max_guests) and all-zero (0, 0, 0) are valid.
- Exceeding max_guests or negative numbers are rejected with HTTP 400.
- SQLite persistence and automatic schema migration preserve all 4 new columns.
"""

import os
import tempfile
import unittest
from http import HTTPStatus

from modules.ai_assistant.repository import AIRepository
from modules.event_collaboration.repository import CollaborationRepository
from modules.event_management.repository import EventRepository
from modules.guest_management.repository import GuestRepository, SQLiteGuestRepository
from modules.guest_management.service import GuestManagementService
from modules.task_management.repository import TaskRepository
from modules.user_accounts.repository import UserRepository
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request
from modules.vendor_management.repository import VendorRepository


class TestSplitPartyRSVP(unittest.TestCase):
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
        handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/register",
            {
                "first_name": "Host",
                "last_name": "User",
                "email": "host@example.com",
                "password": "Password1!",
                "confirm_password": "Password1!",
            },
        )
        _, login = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/login",
            {"email": "host@example.com", "password": "Password1!"},
        )
        self.token = login["session_token"]
        _, ev = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {
                "name": "בר מצווה",
                "event_type": "Party",
                "event_date": "2027-09-10",
                "expected_attendees": 80,
            },
            auth_token=self.token,
        )
        self.event_id = ev["event"]["event_id"]

    def test_finite_max_guests_allows_partial_split_and_blocks_overflow(self) -> None:
        # Manager invites Cohen Family with max_guests=5
        s_create, created = handle_api_request(
            self.ctx,
            "POST",
            "/api/guests/create",
            {"event_id": self.event_id, "name": "משפחת כהן", "max_guests": 5},
            auth_token=self.token,
        )
        self.assertEqual(s_create, HTTPStatus.CREATED)
        token = created["guest"]["rsvp_token"]
        self.assertEqual(created["guest"]["max_guests"], 5)

        # Partial split response: 2 attending, 1 maybe, 1 declined -> total 4 <= 5 (1 unanswered)
        s_ok, resp = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/respond",
            {"token": token, "attending_count": 2, "maybe_count": 1, "declined_count": 1},
        )
        self.assertEqual(s_ok, HTTPStatus.OK)
        g = resp["guest"]
        self.assertEqual(g["attending_count"], 2)
        self.assertEqual(g["maybe_count"], 1)
        self.assertEqual(g["declined_count"], 1)
        self.assertEqual(g["unanswered_count"], 1)
        self.assertEqual(g["headcount"], 2)
        self.assertEqual(g["rsvp_status"], "attending")

        # All-zero (0, 0, 0) is also allowed -> pending, 5 unanswered
        s_zero, resp_zero = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/respond",
            {"token": token, "attending_count": 0, "maybe_count": 0, "declined_count": 0},
        )
        self.assertEqual(s_zero, HTTPStatus.OK)
        self.assertEqual(resp_zero["guest"]["rsvp_status"], "pending")
        self.assertEqual(resp_zero["guest"]["unanswered_count"], 5)

        # Exceeding max_guests (3 + 2 + 1 = 6 > 5) -> 400
        s_over, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/respond",
            {"token": token, "attending_count": 3, "maybe_count": 2, "declined_count": 1},
        )
        self.assertEqual(s_over, HTTPStatus.BAD_REQUEST)

        # Negative number -> 400
        s_neg, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/respond",
            {"token": token, "attending_count": -1, "maybe_count": 0, "declined_count": 0},
        )
        self.assertEqual(s_neg, HTTPStatus.BAD_REQUEST)

    def test_unlimited_max_guests_allows_arbitrary_non_negative_split(self) -> None:
        # Manager invites VIP group with max_guests=None (infinite / unlimited)
        s_create, created = handle_api_request(
            self.ctx,
            "POST",
            "/api/guests/create",
            {"event_id": self.event_id, "name": "קבוצת חברים", "max_guests": None},
            auth_token=self.token,
        )
        self.assertEqual(s_create, HTTPStatus.CREATED)
        token = created["guest"]["rsvp_token"]
        self.assertIsNone(created["guest"]["max_guests"])

        s_ok, resp = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/respond",
            {"token": token, "attending_count": 12, "maybe_count": 5, "declined_count": 3},
        )
        self.assertEqual(s_ok, HTTPStatus.OK)
        self.assertEqual(resp["guest"]["headcount"], 12)
        self.assertIsNone(resp["guest"]["unanswered_count"])

        # Summary aggregates people across categories
        s_list, listed = handle_api_request(
            self.ctx,
            "GET",
            "/api/guests",
            {},
            auth_token=self.token,
            query_params={"event_id": self.event_id},
        )
        self.assertEqual(s_list, HTTPStatus.OK)
        self.assertEqual(listed["summary"]["total_attending_people"], 12)
        self.assertEqual(listed["summary"]["total_maybe_people"], 5)
        self.assertEqual(listed["summary"]["total_declined_people"], 3)

    def test_sqlite_persists_max_guests_and_split_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "guests_split.db")
            repo = SQLiteGuestRepository(db_path)
            svc = GuestManagementService(repo, access_checker=lambda eid, uid: "edit")
            g = svc.add_guest(self.event_id, "host@example.com", name="משפחת לוי", max_guests=4)
            svc.submit_public_rsvp(g.rsvp_token, attending_count=1, maybe_count=2, declined_count=0)

            reopened = SQLiteGuestRepository(db_path)
            loaded = reopened.get_by_id(g.guest_id)
            assert loaded is not None
            self.assertEqual(loaded.max_guests, 4)
            self.assertEqual(loaded.attending_count, 1)
            self.assertEqual(loaded.maybe_count, 2)
            self.assertEqual(loaded.declined_count, 0)
            self.assertEqual(loaded.unanswered_count, 1)

    def test_open_public_registration_link_enforces_max_guests(self) -> None:
        # Configure open registration link to allow registrant + 1 (max_guests = 2)
        s_cfg, cfg_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/public-rsvp",
            {"event_id": self.event_id, "public_rsvp_max_guests": 2},
            auth_token=self.token,
        )
        self.assertEqual(s_cfg, HTTPStatus.OK)
        pub_token = cfg_res["event"]["public_rsvp_token"]
        self.assertTrue(bool(pub_token))
        self.assertEqual(cfg_res["event"]["public_rsvp_max_guests"], 2)

        # Public GET (no login) returns event info and quota
        s_get, get_res = handle_api_request(
            self.ctx,
            "GET",
            "/api/rsvp/open",
            {},
            query_params={"token": pub_token},
        )
        self.assertEqual(s_get, HTTPStatus.OK)
        self.assertEqual(get_res["event"]["public_rsvp_max_guests"], 2)

        # Exceeding max_guests=2 is rejected with 400
        s_over, over_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/open",
            {"token": pub_token, "name": "אורח חורג", "attending_count": 3},
        )
        self.assertEqual(s_over, HTTPStatus.BAD_REQUEST)
        self.assertFalse(over_res["ok"])

        # Valid self-registration (registrant + 1 = 2 attending) succeeds with 201
        s_ok, ok_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/rsvp/open",
            {
                "token": pub_token,
                "name": "רוני ישראלי",
                "phone": "054-7654321",
                "attending_count": 2,
                "maybe_count": 0,
                "declined_count": 0,
            },
        )
        self.assertEqual(s_ok, HTTPStatus.CREATED)
        self.assertEqual(ok_res["guest"]["name"], "רוני ישראלי")
        self.assertEqual(ok_res["guest"]["max_guests"], 2)
        self.assertEqual(ok_res["guest"]["attending_count"], 2)
        self.assertEqual(ok_res["guest"]["rsvp_status"], "attending")


if __name__ == "__main__":
    unittest.main()

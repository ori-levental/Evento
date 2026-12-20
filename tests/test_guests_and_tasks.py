"""
Unit & Unified API tests for Module 6 (Guest Management & Public RSVP Portal)
and Module 7 (Event Task Management) – Epics #1, #11, #21.
"""

import os
import secrets
import tempfile
import unittest
from datetime import date, timedelta
from http import HTTPStatus

from modules.ai_assistant.repository import AIRepository
from modules.event_collaboration.repository import CollaborationRepository
from modules.event_management.repository import EventRepository
from modules.guest_management import (
    GuestManagementService,
    GuestNotFoundError,
    GuestPermissionError,
    GuestRepository,
    GuestValidationError,
    SQLiteGuestRepository,
)
from modules.task_management import (
    SQLiteTaskRepository,
    TaskManagementService,
    TaskNotFoundError,
    TaskPermissionError,
    TaskRepository,
    TaskValidationError,
)
from modules.user_accounts.repository import UserRepository
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request
from modules.vendor_management.repository import VendorRepository


def _strong_password() -> str:
    return f"Evt{secrets.token_hex(4)}!9A"


class TestGuestAndTaskModules(unittest.TestCase):
    def test_guest_crud_search_rsvp_and_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = SQLiteGuestRepository(os.path.join(tmpdir, "guests.db"))
            access = {("ev-1", "owner@example.com"): "edit", ("ev-1", "viewer@example.com"): "view"}
            svc = GuestManagementService(repo, lambda eid, uid: access.get((eid, uid)))

            g1 = svc.add_guest(
                "ev-1", "owner@example.com",
                name="דוד כהן", email="david@example.com", phone="052-1234567", plus_ones=1,
            )
            self.assertTrue(bool(g1.rsvp_token))
            self.assertEqual(g1.rsvp_status, "pending")

            # Public RSVP without login
            confirmed = svc.submit_public_rsvp(g1.rsvp_token, "attending", plus_ones=2, dietary_notes="צמחוני")
            self.assertEqual(confirmed.rsvp_status, "attending")
            self.assertEqual(confirmed.headcount, 3)

            # Search and filter
            found = svc.list_guests("ev-1", "viewer@example.com", rsvp_status="attending", search="דוד")
            self.assertEqual(len(found), 1)
            self.assertEqual(svc.summary(found)["confirmed_headcount"], 3)

            # Viewer cannot edit or delete
            with self.assertRaises(GuestPermissionError):
                svc.update_guest(g1.guest_id, "viewer@example.com", name="שינוי")
            with self.assertRaises(GuestValidationError):
                svc.add_guest("ev-1", "owner@example.com", name="", plus_ones=20)
            with self.assertRaises(GuestNotFoundError):
                svc.get_public_rsvp("nonexistent-token")

            self.assertTrue(svc.delete_guest(g1.guest_id, "owner@example.com"))
            self.assertEqual(len(svc.list_guests("ev-1", "owner@example.com")), 0)

    def test_task_crud_permissions_and_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = SQLiteTaskRepository(os.path.join(tmpdir, "tasks.db"))
            access = {("ev-1", "owner@example.com"): "edit", ("ev-1", "viewer@example.com"): "view"}
            svc = TaskManagementService(repo, lambda eid, uid: access.get((eid, uid)))

            t1 = svc.add_task("ev-1", "owner@example.com", title="סגירת תפריט", due_date="2027-01-15", priority="high")
            t2 = svc.add_task("ev-1", "owner@example.com", title="שליחת הזמנות", priority="medium")
            svc.update_task(t1.task_id, "owner@example.com", status="done")

            tasks = svc.list_tasks("ev-1", "viewer@example.com")
            self.assertEqual(len(tasks), 2)
            # Open tasks sort before completed tasks
            self.assertEqual(tasks[0].task_id, t2.task_id)
            summary = svc.summary(tasks)
            self.assertEqual(summary["done"], 1)
            self.assertEqual(summary["completion_pct"], 50)

            with self.assertRaises(TaskPermissionError):
                svc.delete_task(t1.task_id, "viewer@example.com")
            with self.assertRaises(TaskValidationError):
                svc.add_task("ev-1", "owner@example.com", title="", due_date="not-a-date")
            with self.assertRaises(TaskNotFoundError):
                svc.update_task("missing", "owner@example.com", status="done")

            self.assertTrue(svc.delete_task(t1.task_id, "owner@example.com"))


class TestGuestsAndTasksUnifiedAPI(unittest.TestCase):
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
        pw = _strong_password()
        handle_api_request(
            self.ctx, "POST", "/api/auth/register",
            {"first_name": "Israel", "last_name": "Israeli", "email": "israel@example.com", "password": pw, "confirm_password": pw},
        )
        _, login = handle_api_request(self.ctx, "POST", "/api/auth/login", {"email": "israel@example.com", "password": pw})
        self.token = login["session_token"]
        ev_date = (date.today() + timedelta(days=30)).isoformat()
        _, ev = handle_api_request(
            self.ctx, "POST", "/api/events/create",
            {"name": "חתונה", "event_type": "Wedding", "event_date": ev_date, "expected_attendees": 120},
            auth_token=self.token,
        )
        self.event_id = ev["event"]["event_id"]

    def test_guests_public_rsvp_and_tasks_api_end_to_end(self) -> None:
        # Anonymous blocked on /api/guests and /api/tasks
        s_g, _ = handle_api_request(self.ctx, "GET", "/api/guests", {}, query_params={"event_id": self.event_id})
        s_t, _ = handle_api_request(self.ctx, "GET", "/api/tasks", {}, query_params={"event_id": self.event_id})
        self.assertEqual(s_g, HTTPStatus.UNAUTHORIZED)
        self.assertEqual(s_t, HTTPStatus.UNAUTHORIZED)

        # Create guest & confirm via public RSVP without auth token
        st, created = handle_api_request(
            self.ctx, "POST", "/api/guests/create",
            {"event_id": self.event_id, "name": "שרה לוי", "email": "sara@example.com"},
            auth_token=self.token,
        )
        self.assertEqual(st, HTTPStatus.CREATED)
        rsvp_token = created["guest"]["rsvp_token"]

        st, pub_get = handle_api_request(self.ctx, "GET", "/api/rsvp", {}, query_params={"token": rsvp_token})
        self.assertEqual(st, HTTPStatus.OK)
        self.assertEqual(pub_get["event"]["name"], "חתונה")

        st, pub_post = handle_api_request(
            self.ctx, "POST", "/api/rsvp/respond",
            {"token": rsvp_token, "rsvp_status": "attending", "plus_ones": 1, "dietary_notes": "ללא גלוטן"},
        )
        self.assertEqual(st, HTTPStatus.OK)
        self.assertEqual(pub_post["guest"]["headcount"], 2)

        # Create & update task
        st, t_res = handle_api_request(
            self.ctx, "POST", "/api/tasks/create",
            {"event_id": self.event_id, "title": "אישור סידורי הושבה", "priority": "high"},
            auth_token=self.token,
        )
        self.assertEqual(st, HTTPStatus.CREATED)
        task_id = t_res["task"]["task_id"]

        st, _ = handle_api_request(
            self.ctx, "POST", "/api/tasks/update",
            {"task_id": task_id, "status": "done"},
            auth_token=self.token,
        )
        self.assertEqual(st, HTTPStatus.OK)

        # AI context reflects live guests & tasks
        ai_ctx = self.ctx.build_ai_event_context(self.event_id)
        self.assertEqual(ai_ctx["guest_count"], 1)
        self.assertEqual(ai_ctx["confirmed_headcount"], 2)
        self.assertEqual(ai_ctx["task_count"], 1)
        self.assertEqual(ai_ctx["completed_tasks"], 1)


if __name__ == "__main__":
    unittest.main()

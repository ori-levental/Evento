"""
Unit & end-to-end tests for the Supabase Cloud DB layer (modules/supabase_db/)
using an in-memory mock PostgREST HTTP transport (zero network required).
"""

import json
import secrets
import unittest
from datetime import date, timedelta
from http import HTTPStatus
from typing import Any, Dict, List, Optional, Tuple
from urllib import parse as urllib_parse

from modules.supabase_db import (
    SupabaseError,
    SupabaseRestClient,
    is_supabase_configured,
)
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request


class MockPostgREST:
    """Minimal in-memory PostgREST simulator supporting GET/POST upsert/PATCH/DELETE."""

    def __init__(self) -> None:
        self.tables: Dict[str, List[Dict[str, Any]]] = {}
        self.calls: List[Tuple[str, str]] = []

    def _matches(self, row: Dict[str, Any], filters: Dict[str, str]) -> bool:
        for col, expr in filters.items():
            if col in ("select", "order", "limit", "on_conflict"):
                continue
            if expr.startswith("eq."):
                val = expr[3:]
                if str(row.get(col, "")) != val:
                    return False
        return True

    def __call__(
        self,
        method: str,
        url: str,
        headers: Dict[str, str],
        body: Optional[bytes],
        timeout: float,
    ) -> Tuple[int, bytes]:
        self.calls.append((method, url))
        parsed = urllib_parse.urlparse(url)
        table = parsed.path.rsplit("/rest/v1/", 1)[-1]
        qs = {k: v[0] for k, v in urllib_parse.parse_qs(parsed.query).items()}
        rows = self.tables.setdefault(table, [])

        if method == "GET":
            matched = [dict(r) for r in rows if self._matches(r, qs)]
            order = qs.get("order", "")
            if order:
                first_order = order.split(",")[0]
                col, _, direction = first_order.partition(".")
                matched.sort(key=lambda r: str(r.get(col, "")), reverse=(direction == "desc"))
            if "limit" in qs:
                matched = matched[: int(qs["limit"])]
            return 200, json.dumps(matched).encode("utf-8")

        if method == "POST":
            payload = json.loads(body.decode("utf-8"))
            conflict_col = qs.get("on_conflict")
            if conflict_col:
                rows[:] = [r for r in rows if r.get(conflict_col) != payload.get(conflict_col)]
            rows.append(dict(payload))
            return 201, json.dumps([payload]).encode("utf-8")

        if method == "PATCH":
            changes = json.loads(body.decode("utf-8"))
            updated = []
            for r in rows:
                if self._matches(r, qs):
                    r.update(changes)
                    updated.append(dict(r))
            return 200, json.dumps(updated).encode("utf-8")

        if method == "DELETE":
            kept, deleted = [], []
            for r in rows:
                if self._matches(r, qs):
                    deleted.append(dict(r))
                else:
                    kept.append(r)
            rows[:] = kept
            return 200, json.dumps(deleted).encode("utf-8")

        raise SupabaseError(f"Unsupported method {method}")


class TestSupabaseCloudDB(unittest.TestCase):
    def test_is_supabase_configured_helper(self) -> None:
        self.assertFalse(is_supabase_configured("", ""))
        self.assertFalse(is_supabase_configured("https://demo.supabase.co", ""))
        self.assertTrue(is_supabase_configured("https://demo.supabase.co", "sb_test_key"))
        # Normalizes SUPABASE_URL even if user pasted a trailing /rest/v1 path
        c = SupabaseRestClient(url="https://demo.supabase.co/rest/v1/", api_key="sb_test_key")
        self.assertEqual(c._build_url("users"), "https://demo.supabase.co/rest/v1/users")

    def test_full_end_to_end_across_all_7_modules_on_supabase(self) -> None:
        mock_pg = MockPostgREST()
        client = SupabaseRestClient(
            url="https://demo.supabase.co",
            api_key="sb_test_key",
            transport=mock_pg,
        )
        ctx = UserAccountsAppContext(supabase_client=client)
        self.assertEqual(ctx.db_backend, "Supabase Cloud")
        ctx.ai_ctx.service.llm_client = lambda prompt, c, h: None

        pw = f"Evt{secrets.token_hex(4)}!9A"
        st, _ = handle_api_request(
            ctx, "POST", "/api/auth/register",
            {"first_name": "Israel", "last_name": "Israeli", "email": "sb@example.com", "password": pw, "confirm_password": pw},
        )
        self.assertEqual(st, HTTPStatus.CREATED)
        st, login = handle_api_request(ctx, "POST", "/api/auth/login", {"email": "sb@example.com", "password": pw})
        self.assertEqual(st, HTTPStatus.OK)
        token = login["session_token"]

        # Create Event
        ev_date = (date.today() + timedelta(days=20)).isoformat()
        st, ev = handle_api_request(
            ctx, "POST", "/api/events/create",
            {"name": "אירוע ענן", "event_type": "Wedding", "event_date": ev_date, "expected_attendees": 100},
            auth_token=token,
        )
        self.assertEqual(st, HTTPStatus.CREATED)
        event_id = ev["event"]["event_id"]

        # Add Collaborator, Vendor, Guest (+ public RSVP), Task, and AI Chat
        st, _ = handle_api_request(
            ctx, "POST", "/api/collaboration/add",
            {"event_id": event_id, "collaborator_email": "co@example.com", "role": "co_organizer"},
            auth_token=token,
        )
        self.assertEqual(st, HTTPStatus.CREATED)

        st, _ = handle_api_request(
            ctx, "POST", "/api/vendors/create",
            {"event_id": event_id, "name": "אולם הענן", "category": "Venue", "phone": "050-1112233", "quoted_price": 20000, "is_selected": True},
            auth_token=token,
        )
        self.assertEqual(st, HTTPStatus.CREATED)

        st, g_res = handle_api_request(
            ctx, "POST", "/api/guests/create",
            {"event_id": event_id, "name": "אורח ענן"},
            auth_token=token,
        )
        self.assertEqual(st, HTTPStatus.CREATED)
        st, _ = handle_api_request(
            ctx, "POST", "/api/rsvp/respond",
            {"token": g_res["guest"]["rsvp_token"], "rsvp_status": "attending", "plus_ones": 1},
        )
        self.assertEqual(st, HTTPStatus.OK)

        st, _ = handle_api_request(
            ctx, "POST", "/api/tasks/create",
            {"event_id": event_id, "title": "בדיקת ענן", "priority": "high"},
            auth_token=token,
        )
        self.assertEqual(st, HTTPStatus.CREATED)

        st, ai_res = handle_api_request(
            ctx, "POST", "/api/ai/chat",
            {"event_id": event_id, "message": "איך נראה התקציב?"},
            auth_token=token,
        )
        self.assertEqual(st, HTTPStatus.OK)
        self.assertIn("20,000", ai_res["assistant_message"]["content"])

        # Verify all 7 module tables were populated in Supabase
        for table in ("users", "user_sessions", "events", "event_collaborators", "vendors", "guests", "event_tasks", "ai_messages"):
            self.assertGreaterEqual(len(mock_pg.tables.get(table, [])), 1, f"Table {table} should have data")


if __name__ == "__main__":
    unittest.main()

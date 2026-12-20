"""
Unit tests for the standalone Context-Aware AI Planning Assistant module
(Epics #31 & #116, Feature #437, User Story #438).
"""

import os
import tempfile
import unittest
from datetime import date, timedelta
from urllib import error as urllib_error

from modules.ai_assistant import (
    AIAssistantService,
    AIPermissionError,
    AIRepository,
    AIValidationError,
    EventPlanningContext,
    GeminiRestClient,
    SQLiteAIRepository,
    is_mutating_request,
)


def _sample_context(days_ahead: int = 20) -> dict:
    event_day = (date.today() + timedelta(days=days_ahead)).isoformat()
    return {
        "name": "החתונה של ישראל ישראלי",
        "event_type": "Wedding",
        "event_date": event_day,
        "expected_attendees": 220,
        "vendor_count": 1,
        "vendor_categories": ["Venue"],
        "total_quoted": 45000.0,
        "total_paid": 15000.0,
        "balance_due": 30000.0,
        "collaborator_count": 0,
    }


class TestAIAssistantModule(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = AIRepository()
        self.access_map = {
            ("ev-1", "owner@example.com"): "edit",
            ("ev-1", "co@example.com"): "edit",
            ("ev-1", "viewer@example.com"): "view",
        }
        self.service = AIAssistantService(
            repository=self.repo,
            access_checker=lambda eid, uid: self.access_map.get((eid, uid)),
            context_provider=lambda eid: _sample_context() if eid == "ev-1" else None,
            llm_client=lambda prompt, ctx, hist: None,
        )

    def test_default_service_denies_access_without_checker(self) -> None:
        locked = AIAssistantService()
        with self.assertRaises(AIPermissionError):
            locked.get_history("ev-1", "owner@example.com")

    def test_stranger_and_anonymous_are_denied(self) -> None:
        with self.assertRaises(AIPermissionError):
            self.service.send_message("ev-1", "", "מה חסר לי?")
        with self.assertRaises(AIPermissionError):
            self.service.send_message("ev-1", "stranger@example.com", "מה חסר לי?")

    def test_validation_rejects_empty_too_long_and_invalid_focus(self) -> None:
        with self.assertRaises(AIValidationError):
            self.service.send_message("ev-1", "owner@example.com", "   ")
        with self.assertRaises(AIValidationError):
            self.service.send_message("ev-1", "owner@example.com", "א" * 1001)
        with self.assertRaises(AIValidationError):
            self.service.send_message("", "owner@example.com", "המלצות")
        with self.assertRaises(AIValidationError):
            self.service.generate_recommendations("ev-1", "owner@example.com", focus="invalid")

    def test_context_aware_chat_and_persistence(self) -> None:
        user_msg, ai_msg, ctx = self.service.send_message(
            "ev-1", "owner@example.com", "תן לי ניתוח תקציב לאירוע"
        )
        self.assertEqual(user_msg.role, "user")
        self.assertEqual(ai_msg.role, "assistant")
        self.assertEqual(ai_msg.source, "context_engine")
        self.assertIn("45,000", ai_msg.content)
        self.assertIn("30,000", ai_msg.content)
        self.assertEqual(ctx["expected_attendees"], 220)

        history, _ = self.service.get_history("ev-1", "owner@example.com")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0].message_id, user_msg.message_id)
        self.assertEqual(history[1].message_id, ai_msg.message_id)

    def test_recommendations_cover_tasks_budget_vendors_and_timeline(self) -> None:
        ai_msg, recs, _ = self.service.generate_recommendations("ev-1", "owner@example.com", focus="all")
        self.assertIn("tasks", recs)
        self.assertIn("budget", recs)
        self.assertIn("vendors", recs)
        self.assertIn("timeline", recs)
        self.assertIn("קייטרינג", ai_msg.content)
        self.assertIn("צילום", ai_msg.content)
        self.assertIn("Co-Organizer", ai_msg.content)

    def test_read_only_guardrail_blocks_mutating_requests(self) -> None:
        self.assertTrue(is_mutating_request("תמחק את האירוע בבקשה"))
        self.assertTrue(is_mutating_request("Please delete the vendor now"))
        _, ai_msg, _ = self.service.send_message(
            "ev-1", "owner@example.com", "תמחק את כל הספקים שלי"
        )
        self.assertIn("Read-Only", ai_msg.content)
        self.assertEqual(ai_msg.source, "context_engine")

    def test_viewer_can_chat_but_cannot_clear_history(self) -> None:
        self.service.send_message("ev-1", "viewer@example.com", "מה הלוז המומלץ?")
        with self.assertRaises(AIPermissionError):
            self.service.clear_history("ev-1", "viewer@example.com")
        deleted = self.service.clear_history("ev-1", "co@example.com")
        self.assertEqual(deleted, 2)

    def test_gemini_client_success_and_graceful_fallback(self) -> None:
        ctx = EventPlanningContext.from_dict("ev-1", _sample_context())
        captured_headers = {}

        def _ok_post(url, payload, headers, timeout):
            captured_headers.update(headers)
            self.assertNotIn("key=", url)
            return {"candidates": [{"content": {"parts": [{"text": "תשובת Gemini מותאמת אישית"}]}}]}

        ok_client = GeminiRestClient(api_key="test-key-not-real", http_post=_ok_post)
        self.assertEqual(ok_client("תן טיפ", ctx, []), "תשובת Gemini מותאמת אישית")
        self.assertEqual(captured_headers.get("x-goog-api-key"), "test-key-not-real")

        def _failing_post(url, payload, headers, timeout):
            raise urllib_error.URLError("offline")

        failing_client = GeminiRestClient(api_key="test-key-not-real", http_post=_failing_post)
        self.assertIsNone(failing_client("תן טיפ", ctx, []))

        empty_key_client = GeminiRestClient(api_key="")
        self.assertIsNone(empty_key_client("תן טיפ", ctx, []))

    def test_sqlite_repository_persists_limits_and_clears(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_ai.db")
            sql_repo = SQLiteAIRepository(db_path)
            svc = AIAssistantService(
                repository=sql_repo,
                access_checker=lambda eid, uid: "edit",
                context_provider=lambda eid: _sample_context(days_ahead=5),
                llm_client=lambda prompt, ctx, hist: None,
            )
            _, ai_msg, _ = svc.send_message("ev-1", "owner@example.com", "מה דחוף ללוח הזמנים?")
            svc.send_message("ev-1", "owner@example.com", "תן לי גם ניתוח תקציב")
            self.assertIn("דחיפות גבוהה", ai_msg.content)

            reopened = SQLiteAIRepository(db_path)
            loaded = reopened.list_by_event("ev-1")
            self.assertEqual(len(loaded), 4)
            self.assertEqual([m.role for m in loaded], ["user", "assistant", "user", "assistant"])
            # SQLite LIMIT pushdown returns the newest 2 messages in chronological order
            limited = reopened.list_by_event("ev-1", limit=2)
            self.assertEqual(len(limited), 2)
            self.assertEqual([m.role for m in limited], ["user", "assistant"])
            self.assertEqual(reopened.clear_by_event("ev-1"), 4)
            self.assertEqual(len(reopened.list_by_event("ev-1")), 0)


if __name__ == "__main__":
    unittest.main()

"""
Unit tests for the standalone Core Event Management HTTP/JSON API (web_server.py).
Uses Israel Israeli persona.
"""

import os
import sys
import unittest
from http import HTTPStatus

# Ensure the project root is in sys.path when running this test file directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.event_management.repository import SQLiteEventRepository
from modules.event_management.web_server import EventManagementAppContext, handle_api_request


class TestEventManagementWebAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = EventManagementAppContext(repository=SQLiteEventRepository(":memory:"))
        self.organizer_id = "israel.israeli@example.com"

    def test_full_event_api_workflow(self) -> None:
        # 1. Create Event 1
        status, res1 = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {},
            {
                "organizer_id": self.organizer_id,
                "name": "Israel Israeli's Wedding",
                "event_type": "Wedding",
                "event_date": "2027-05-20",
                "expected_attendees": 250,
            },
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        event1_id = res1["event"]["event_id"]

        # 2. Create Event 2
        status, res2 = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {},
            {
                "organizer_id": self.organizer_id,
                "name": "Israel Israeli's Birthday",
                "event_type": "Birthday",
                "event_date": "2027-01-10",
                "expected_attendees": 40,
            },
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        event2_id = res2["event"]["event_id"]

        # 3. List organizer events
        status, list_res = handle_api_request(
            self.ctx, "GET", "/api/events", {"organizer_id": self.organizer_id}, {}
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(list_res["events"]), 2)

        # 4. Update Event 1
        status, update_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/update",
            {},
            {
                "event_id": event1_id,
                "organizer_id": self.organizer_id,
                "expected_attendees": 300,
            },
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(update_res["event"]["expected_attendees"], 300)

        # 5. Delete Event 2 and verify Event 1 remains intact
        status, del_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/delete",
            {},
            {
                "event_id": event2_id,
                "organizer_id": self.organizer_id,
            },
        )
        self.assertEqual(status, HTTPStatus.OK)

        status, after_del_list = handle_api_request(
            self.ctx, "GET", "/api/events", {"organizer_id": self.organizer_id}, {}
        )
        self.assertEqual(len(after_del_list["events"]), 1)
        self.assertEqual(after_del_list["events"][0]["event_id"], event1_id)


if __name__ == "__main__":
    unittest.main()


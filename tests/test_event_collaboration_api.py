"""
Unit tests for the standalone Event Collaboration HTTP/JSON API (web_server.py).
Uses Israel Israeli persona.
"""

import os
import sys
import unittest
from http import HTTPStatus

# Ensure the project root is in sys.path when running this test file directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.event_collaboration.repository import SQLiteCollaborationRepository
from modules.event_collaboration.web_server import (
    EventCollaborationAppContext,
    handle_api_request,
)


class TestEventCollaborationWebAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = EventCollaborationAppContext(
            repository=SQLiteCollaborationRepository(":memory:")
        )
        self.event_id = "event-israel-wedding-2027"
        self.owner_email = "israel.israeli@example.com"

    def test_full_collaboration_api_workflow(self) -> None:
        # 1. Add collaborator Dana Israeli
        status, add_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/collaboration/add",
            {},
            {
                "event_id": self.event_id,
                "owner_organizer_id": self.owner_email,
                "collaborator_email": "dana.israeli@example.com",
                "role": "co_organizer",
            },
        )
        self.assertEqual(status, HTTPStatus.CREATED)
        self.assertTrue(add_res["ok"])

        # 2. List collaborators for event
        status, list_res = handle_api_request(
            self.ctx,
            "GET",
            "/api/collaboration/list",
            {"event_id": self.event_id},
            {},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(list_res["collaborators"]), 1)
        self.assertEqual(
            list_res["collaborators"][0]["collaborator_email"],
            "dana.israeli@example.com",
        )

        # 3. List events shared with Dana Israeli
        status, shared_res = handle_api_request(
            self.ctx,
            "GET",
            "/api/collaboration/shared-with-me",
            {"email": "dana.israeli@example.com"},
            {},
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(len(shared_res["shared_events"]), 1)

        # 4. Remove collaborator
        status, rem_res = handle_api_request(
            self.ctx,
            "POST",
            "/api/collaboration/remove",
            {},
            {
                "event_id": self.event_id,
                "owner_organizer_id": self.owner_email,
                "collaborator_email": "dana.israeli@example.com",
            },
        )
        self.assertEqual(status, HTTPStatus.OK)

        status, list_after = handle_api_request(
            self.ctx,
            "GET",
            "/api/collaboration/list",
            {"event_id": self.event_id},
            {},
        )
        self.assertEqual(len(list_after["collaborators"]), 0)


if __name__ == "__main__":
    unittest.main()


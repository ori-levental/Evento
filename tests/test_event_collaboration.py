"""
Unit tests for the standalone Event Collaboration module (Epic 10).
Tests sharing an event with co-organizers, checking shared access, and removing collaborators.
Uses Israel Israeli persona.
"""

import os
import sys
import unittest
from typing import List, Tuple

# Ensure the project root is in sys.path when running this test file directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.event_collaboration import (
    CollaborationPermissionError,
    CollaborationValidationError,
    DuplicateCollaboratorError,
    EventCollaborationService,
    SQLiteCollaborationRepository,
)


class TestEventCollaborationModule(unittest.TestCase):
    def setUp(self) -> None:
        self.sent_emails: List[Tuple[str, str, str]] = []

        def mock_email_sender(to_email: str, subject: str, body: str) -> None:
            self.sent_emails.append((to_email, subject, body))

        self.repo = SQLiteCollaborationRepository(":memory:")
        self.service = EventCollaborationService(
            repository=self.repo,
            email_sender=mock_email_sender,
        )
        self.owner_email = "israel.israeli@example.com"
        self.event_id = "event-israel-wedding-2027"

    def test_add_list_and_remove_collaborator(self) -> None:
        # 1. Israel Israeli shares his event with Dana Israeli
        collab = self.service.add_collaborator(
            event_id=self.event_id,
            owner_organizer_id=self.owner_email,
            collaborator_email="dana.israeli@example.com",
            role="co_organizer",
        )
        self.assertEqual(collab.event_id, self.event_id)
        self.assertEqual(collab.collaborator_email, "dana.israeli@example.com")
        self.assertEqual(len(self.sent_emails), 1)

        # 2. Verify access check for owner, collaborator, and stranger
        self.assertTrue(
            self.service.has_event_access(self.event_id, self.owner_email, self.owner_email)
        )
        self.assertTrue(
            self.service.has_event_access(self.event_id, "dana.israeli@example.com", self.owner_email)
        )
        self.assertFalse(
            self.service.has_event_access(self.event_id, "stranger@example.com", self.owner_email)
        )

        # 3. List collaborators for the event and shared events for Dana
        collabs = self.service.list_event_collaborators(self.event_id)
        self.assertEqual(len(collabs), 1)

        shared_for_dana = self.service.list_shared_events_for_organizer("dana.israeli@example.com")
        self.assertEqual(len(shared_for_dana), 1)
        self.assertEqual(shared_for_dana[0].event_id, self.event_id)

        # 4. Only the owner can remove the collaborator
        with self.assertRaises(CollaborationPermissionError):
            self.service.remove_collaborator(
                event_id=self.event_id,
                owner_organizer_id="other.user@example.com",
                collaborator_email="dana.israeli@example.com",
            )

        removed = self.service.remove_collaborator(
            event_id=self.event_id,
            owner_organizer_id=self.owner_email,
            collaborator_email="dana.israeli@example.com",
        )
        self.assertTrue(removed)
        self.assertFalse(
            self.service.has_event_access(self.event_id, "dana.israeli@example.com", self.owner_email)
        )

    def test_validation_and_duplicate_collaborator_prevention(self) -> None:
        # Owner cannot add themselves as collaborator
        with self.assertRaises(CollaborationValidationError):
            self.service.add_collaborator(
                event_id=self.event_id,
                owner_organizer_id=self.owner_email,
                collaborator_email=self.owner_email,
            )

        # Duplicate collaborator is rejected
        self.service.add_collaborator(
            event_id=self.event_id,
            owner_organizer_id=self.owner_email,
            collaborator_email="dana.israeli@example.com",
        )
        with self.assertRaises(DuplicateCollaboratorError):
            self.service.add_collaborator(
                event_id=self.event_id,
                owner_organizer_id=self.owner_email,
                collaborator_email="dana.israeli@example.com",
            )


if __name__ == "__main__":
    unittest.main()


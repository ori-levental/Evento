"""
Unit tests for the standalone Core Event Management module (Epic 2).
Tests creating, viewing, updating, and deleting multiple events independently
(Objective 1.1 Success Criteria), using Israel Israeli persona.
"""

import os
import sys
import unittest
from datetime import date

# Ensure the project root is in sys.path when running this test file directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.event_management import (
    EventManagementService,
    EventNotFoundError,
    EventPermissionError,
    EventValidationError,
    SQLiteEventRepository,
)


class TestEventManagementModule(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = SQLiteEventRepository(":memory:")
        self.service = EventManagementService(repository=self.repo)
        self.organizer_id = "israel.israeli@example.com"

    def test_objective_1_1_create_two_events_update_and_delete_one_independently(self) -> None:
        """
        Objective 1.1 Success Criteria:
        'A user can create two different events, update their details, and delete one without affecting the other.'
        """
        # 1. Create two different events for Israel Israeli
        event1 = self.service.create_event(
            organizer_id=self.organizer_id,
            name="Israel Israeli's Birthday Party",
            event_type="Birthday",
            event_date="2026-12-10",
            expected_attendees=50,
        )
        event2 = self.service.create_event(
            organizer_id=self.organizer_id,
            name="Israeli Family Gathering",
            event_type="Family Gathering",
            event_date="2026-12-25",
            expected_attendees=120,
        )

        events = self.service.list_organizer_events(self.organizer_id)
        self.assertEqual(len(events), 2)

        # 2. Update details of both events
        updated_event1 = self.service.update_event(
            event_id=event1.event_id,
            organizer_id=self.organizer_id,
            name="Israel Israeli's 30th Birthday",
            expected_attendees=75,
        )
        self.assertEqual(updated_event1.name, "Israel Israeli's 30th Birthday")
        self.assertEqual(updated_event1.expected_attendees, 75)

        updated_event2 = self.service.update_event(
            event_id=event2.event_id,
            organizer_id=self.organizer_id,
            event_date="2026-12-28",
        )
        self.assertEqual(updated_event2.event_date, date(2026, 12, 28))

        # 3. Delete event1 and verify event2 is completely unaffected
        deleted = self.service.delete_event(
            event_id=event1.event_id,
            organizer_id=self.organizer_id,
        )
        self.assertTrue(deleted)

        with self.assertRaises(EventNotFoundError):
            self.service.get_event(event1.event_id)

        remaining_events = self.service.list_organizer_events(self.organizer_id)
        self.assertEqual(len(remaining_events), 1)
        self.assertEqual(remaining_events[0].event_id, event2.event_id)
        self.assertEqual(remaining_events[0].name, "Israeli Family Gathering")
        self.assertEqual(remaining_events[0].expected_attendees, 120)

    def test_event_validation_and_ownership_isolation(self) -> None:
        # Invalid attendees count (< 1)
        with self.assertRaises(EventValidationError):
            self.service.create_event(
                organizer_id=self.organizer_id,
                name="Invalid Event",
                event_type="Party",
                event_date="2026-12-01",
                expected_attendees=0,
            )

        # Invalid date format
        with self.assertRaises(EventValidationError):
            self.service.create_event(
                organizer_id=self.organizer_id,
                name="Invalid Date Event",
                event_type="Party",
                event_date="not-a-date",
                expected_attendees=20,
            )

        # Another organizer cannot modify or delete Israel Israeli's event
        event = self.service.create_event(
            organizer_id=self.organizer_id,
            name="Israel's Private Wedding",
            event_type="Wedding",
            event_date="2027-03-15",
            expected_attendees=200,
        )

        with self.assertRaises(EventPermissionError):
            self.service.update_event(
                event_id=event.event_id,
                organizer_id="other.user@example.com",
                name="Hacked Name",
            )

        with self.assertRaises(EventPermissionError):
            self.service.delete_event(
                event_id=event.event_id,
                organizer_id="other.user@example.com",
            )


if __name__ == "__main__":
    unittest.main()


"""
Unit tests for the standalone Vendor Management module (service + validators + repository).
Uses the Israel Israeli persona.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.vendor_management import (
    SQLiteVendorRepository,
    VendorManagementService,
    VendorNotFoundError,
    VendorPermissionError,
    VendorValidationError,
)

OWNER = "israel.israeli@example.com"
CO = "dana.israeli@example.com"
VIEWER = "moshe.viewer@example.com"
STRANGER = "stranger@example.com"
EVENT = "event-wedding-1"
OTHER_EVENT = "event-birthday-2"


def access_checker(event_id, user_id):
    rules = {
        EVENT: {OWNER: "edit", CO: "edit", VIEWER: "view"},
        OTHER_EVENT: {STRANGER: "edit"},
    }
    return rules.get(event_id, {}).get(user_id)


class TestVendorManagementService(unittest.TestCase):
    def setUp(self) -> None:
        self.service = VendorManagementService(SQLiteVendorRepository(":memory:"), access_checker)

    def _add(self, user=OWNER, event=EVENT, **overrides):
        data = {"name": "Chef Catering", "category": "Catering", "phone": "050-1234567",
                "quoted_price": 30000, "deposit": 5000}
        data.update(overrides)
        return self.service.add_vendor(event_id=event, user_id=user, **data)

    # ---- US: Add a vendor to an event ----
    def test_add_vendor_persists_all_fields(self) -> None:
        v = self._add(email="Chef@Example.com", notes="Arrives at 17:00")
        stored = self.service.repository.get_by_id(v.vendor_id)
        self.assertEqual(stored.name, "Chef Catering")
        self.assertEqual(stored.email, "chef@example.com")
        self.assertEqual(stored.created_by, OWNER)
        self.assertEqual(stored.quoted_price, 30000.0)
        self.assertEqual(stored.payment_status, "not_paid")

    def test_add_vendor_requires_name_and_category_only(self) -> None:
        with self.assertRaises(VendorValidationError) as ctx:
            self.service.add_vendor(event_id=EVENT, user_id=OWNER, name=" ", category="Spaceship")
        errors = " ".join(ctx.exception.errors)
        self.assertIn("שם הספק", errors)
        self.assertIn("קטגוריית", errors)

        # Phone and email are optional
        no_contact = self.service.add_vendor(
            event_id=EVENT, user_id=OWNER, name="Quote Only DJ", category="Music", quoted_price=4000
        )
        self.assertEqual(no_contact.phone, "")
        self.assertEqual(no_contact.email, "")
        self.assertFalse(no_contact.is_selected)

    def test_invalid_phone_email_and_amounts_are_rejected(self) -> None:
        with self.assertRaises(VendorValidationError) as ctx:
            self._add(phone="abc", email="not-an-email", quoted_price=-5, deposit="x")
        self.assertEqual(len(ctx.exception.errors), 4)

    def test_deposit_cannot_exceed_price(self) -> None:
        with self.assertRaises(VendorValidationError):
            self._add(quoted_price=1000, deposit=2000)

    # ---- US: Edit and remove vendors (+ permissions) ----
    def test_co_organizer_can_edit_and_delete(self) -> None:
        v = self._add()
        updated = self.service.update_vendor(v.vendor_id, CO, name="Chef Deluxe", quoted_price=32000)
        self.assertEqual(updated.name, "Chef Deluxe")
        self.assertEqual(updated.quoted_price, 32000.0)
        self.assertTrue(self.service.delete_vendor(v.vendor_id, CO))
        self.assertIsNone(self.service.repository.get_by_id(v.vendor_id))

    def test_viewer_can_list_but_not_edit(self) -> None:
        v = self._add()
        self.assertEqual(len(self.service.list_vendors(EVENT, VIEWER)), 1)
        with self.assertRaises(VendorPermissionError):
            self.service.update_vendor(v.vendor_id, VIEWER, name="Hacked")
        with self.assertRaises(VendorPermissionError):
            self._add(user=VIEWER)

    def test_stranger_cannot_access_other_events_vendors(self) -> None:
        v = self._add()
        with self.assertRaises(VendorPermissionError):
            self.service.list_vendors(EVENT, STRANGER)
        with self.assertRaises(VendorPermissionError):
            self.service.delete_vendor(v.vendor_id, STRANGER)

    def test_unknown_vendor_raises_not_found(self) -> None:
        with self.assertRaises(VendorNotFoundError):
            self.service.update_vendor("missing", OWNER, name="X")

    # ---- US: Filter vendors by category ----
    def test_filter_by_category_and_event_isolation(self) -> None:
        self._add(name="Hall A", category="Venue")
        self._add(name="DJ Max", category="Music", phone="", email="dj@example.com")
        self._add(name="Other event vendor", event=OTHER_EVENT, user=STRANGER)
        self.assertEqual(len(self.service.list_vendors(EVENT, OWNER)), 2)
        music = self.service.list_vendors(EVENT, OWNER, category="Music")
        self.assertEqual([v.name for v in music], ["DJ Max"])
        with self.assertRaises(VendorValidationError):
            self.service.list_vendors(EVENT, OWNER, category="Nope")

    # ---- US: Quotes & payment tracking ----
    def test_payment_status_drives_balance_and_summary(self) -> None:
        a = self._add(name="Venue", category="Venue", quoted_price=50000, deposit=10000)
        b = self._add(name="Photo", category="Photography", quoted_price=8000, deposit=0)
        c = self._add(name="Alt Venue", category="Venue", quoted_price=60000, deposit=0)
        self.service.update_vendor(a.vendor_id, OWNER, payment_status="deposit_paid")
        self.service.update_vendor(b.vendor_id, OWNER, payment_status="fully_paid")

        # None selected yet -> budget totals remain 0 while all 3 quotes are listed
        vendors = self.service.list_vendors(EVENT, OWNER)
        summary = self.service.summary(vendors)
        self.assertEqual(summary["vendor_count"], 3)
        self.assertEqual(summary["selected_count"], 0)
        self.assertEqual(summary["total_quoted"], 0.0)
        self.assertEqual(summary["total_paid"], 0.0)
        self.assertEqual(summary["balance_due"], 0.0)

        # Select Venue + Photo (leave Alt Venue as unselected quote)
        self.service.update_vendor(a.vendor_id, OWNER, is_selected=True)
        self.service.update_vendor(b.vendor_id, OWNER, is_selected=True)
        vendors = self.service.list_vendors(EVENT, OWNER)
        summary = self.service.summary(vendors)
        self.assertEqual(summary["vendor_count"], 3)
        self.assertEqual(summary["selected_count"], 2)
        self.assertEqual(summary["total_quoted"], 58000.0)
        self.assertEqual(summary["total_paid"], 18000.0)
        self.assertEqual(summary["balance_due"], 40000.0)
        self.assertEqual(summary["by_status"]["fully_paid"], 1)
        self.assertFalse(self.service.repository.get_by_id(c.vendor_id).is_selected)

    def test_default_service_denies_access_without_checker(self) -> None:
        service = VendorManagementService(SQLiteVendorRepository(":memory:"))
        with self.assertRaises(VendorPermissionError):
            service.list_vendors(EVENT, OWNER)


if __name__ == "__main__":
    unittest.main()

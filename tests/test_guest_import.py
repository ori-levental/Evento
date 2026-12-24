"""
Unit & Unified API tests for Excel (.xlsx) and CSV guest list import:
- Real .xlsx ZIP/XML workbook with sharedStrings + numeric cells + Hebrew headers.
- Hebrew UTF-8 BOM CSV round-trip (matching exportGuestsCsv format).
- Partial import with duplicate email/phone & invalid rows skipped and reported.
- Viewer permission denied (403) and corrupt/unsupported files rejected (400).
"""

import base64
import io
import unittest
import zipfile
from http import HTTPStatus
from typing import List
from xml.sax.saxutils import escape

from modules.ai_assistant.repository import AIRepository
from modules.event_collaboration.repository import CollaborationRepository
from modules.event_management.repository import EventRepository
from modules.guest_management.repository import GuestRepository
from modules.task_management.repository import TaskRepository
from modules.user_accounts.repository import UserRepository
from modules.user_accounts.web_server import UserAccountsAppContext, handle_api_request
from modules.vendor_management.repository import VendorRepository


def _build_minimal_xlsx(rows: List[List[str]]) -> bytes:
    """Creates a valid minimal .xlsx workbook in memory using stdlib zipfile only."""
    shared_strings: List[str] = []
    ss_index = {}

    def get_ss(val: str) -> int:
        if val not in ss_index:
            ss_index[val] = len(shared_strings)
            shared_strings.append(val)
        return ss_index[val]

    sheet_rows_xml = []
    for r_idx, row in enumerate(rows, start=1):
        cells_xml = []
        for c_idx, val in enumerate(row):
            col_letter = chr(ord("A") + c_idx)
            ref = f"{col_letter}{r_idx}"
            if val == "":
                continue
            if val.isdigit():
                cells_xml.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                idx = get_ss(val)
                cells_xml.append(f'<c r="{ref}" t="s"><v>{idx}</v></c>')
        sheet_rows_xml.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    ss_items = "".join(f"<si><t>{escape(s)}</t></si>" for s in shared_strings)
    shared_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">{ss_items}</sst>'
    )
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
        "</worksheet>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/sharedStrings.xml", shared_xml.encode("utf-8"))
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml.encode("utf-8"))
    return buf.getvalue()


class TestGuestExcelCsvImport(unittest.TestCase):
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
        self.owner_token = self._register_and_login("Owner", "One", "owner@example.com")
        self.viewer_token = self._register_and_login("View", "Only", "viewer@example.com")
        _, ev = handle_api_request(
            self.ctx,
            "POST",
            "/api/events/create",
            {
                "name": "חתונת ייבוא",
                "event_type": "Wedding",
                "event_date": "2027-10-12",
                "expected_attendees": 150,
            },
            auth_token=self.owner_token,
        )
        self.event_id = ev["event"]["event_id"]
        handle_api_request(
            self.ctx,
            "POST",
            "/api/collaboration/add",
            {"event_id": self.event_id, "collaborator_email": "viewer@example.com", "role": "viewer"},
            auth_token=self.owner_token,
        )

    def _register_and_login(self, first: str, last: str, email: str) -> str:
        handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/register",
            {
                "first_name": first,
                "last_name": last,
                "email": email,
                "password": "Password1!",
                "confirm_password": "Password1!",
            },
        )
        _, login = handle_api_request(
            self.ctx,
            "POST",
            "/api/auth/login",
            {"email": email, "password": "Password1!"},
        )
        return login["session_token"]

    def test_import_real_xlsx_with_hebrew_headers_and_split_counts(self) -> None:
        xlsx_bytes = _build_minimal_xlsx([
            ["שם", "אימייל", "טלפון", "מקסימום נפשות", "מגיעים", "לא יודעים", "לא מגיעים", "הערות תזונה"],
            ["משפחת כהן", "cohen@example.com", "050-1234567", "5", "3", "1", "0", "צמחוני"],
            ["דנה לוי", "dana@example.com", "052-7654321", "ללא הגבלה", "2", "0", "0", ""],
        ])
        status, payload = handle_api_request(
            self.ctx,
            "POST",
            "/api/guests/import",
            {
                "event_id": self.event_id,
                "filename": "guests.xlsx",
                "content_base64": base64.b64encode(xlsx_bytes).decode("ascii"),
            },
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(payload["imported_count"], 2)
        self.assertEqual(payload["skipped_count"], 0)

        cohen = payload["guests"][0]
        self.assertEqual(cohen["name"], "משפחת כהן")
        self.assertEqual(cohen["max_guests"], 5)
        self.assertEqual(cohen["attending_count"], 3)
        self.assertEqual(cohen["maybe_count"], 1)
        self.assertEqual(cohen["unanswered_count"], 1)

        dana = payload["guests"][1]
        self.assertIsNone(dana["max_guests"])
        self.assertEqual(dana["attending_count"], 2)

    def test_import_csv_roundtrip_and_partial_skip_on_duplicates_and_errors(self) -> None:
        csv_text = (
            "\ufeff"
            '"שם","אימייל","טלפון","מקס׳ נפשות","מגיעים","לא יודעים","לא מגיעים","הערות תזונה"\r\n'
            '"יוסי אברהם","yossi@example.com","054-1112233","4","2","0","1","ללא גלוטן"\r\n'
            '"כפול","yossi@example.com","","2","1","0","0",""\r\n'
            '"חורג מכסה","over@example.com","","2","3","0","0",""\r\n'
        )
        status, payload = handle_api_request(
            self.ctx,
            "POST",
            "/api/guests/import",
            {
                "event_id": self.event_id,
                "filename": "evento_guests.csv",
                "content_base64": base64.b64encode(csv_text.encode("utf-8")).decode("ascii"),
            },
            auth_token=self.owner_token,
        )
        self.assertEqual(status, HTTPStatus.OK)
        self.assertEqual(payload["imported_count"], 1)
        self.assertEqual(payload["skipped_count"], 2)
        self.assertEqual(len(payload["errors"]), 2)
        self.assertIn("שורה 3", payload["errors"][0])
        self.assertIn("שורה 4", payload["errors"][1])

    def test_viewer_denied_and_corrupt_or_unsupported_files_rejected(self) -> None:
        csv_b64 = base64.b64encode("שם\nאורח\n".encode("utf-8")).decode("ascii")
        s_viewer, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/guests/import",
            {"event_id": self.event_id, "filename": "list.csv", "content_base64": csv_b64},
            auth_token=self.viewer_token,
        )
        self.assertEqual(s_viewer, HTTPStatus.FORBIDDEN)

        s_bad_ext, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/guests/import",
            {"event_id": self.event_id, "filename": "list.pdf", "content_base64": csv_b64},
            auth_token=self.owner_token,
        )
        self.assertEqual(s_bad_ext, HTTPStatus.BAD_REQUEST)

        s_bad_zip, _ = handle_api_request(
            self.ctx,
            "POST",
            "/api/guests/import",
            {"event_id": self.event_id, "filename": "broken.xlsx", "content_base64": csv_b64},
            auth_token=self.owner_token,
        )
        self.assertEqual(s_bad_zip, HTTPStatus.BAD_REQUEST)


if __name__ == "__main__":
    unittest.main()

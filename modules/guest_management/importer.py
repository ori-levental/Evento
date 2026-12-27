"""
Zero-dependency Excel (.xlsx) and CSV guest list parser using Python's stdlib only
(zipfile + xml.etree.ElementTree + csv). Supports Hebrew and English column headers.
"""

import csv
import io
import re
import zipfile
from typing import Any, Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET

from .validators import GuestValidationError

MAX_IMPORT_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_IMPORT_ROWS = 500

_HEADER_MAP: Dict[str, str] = {
    # Name
    "שם": "name",
    "שם מלא": "name",
    "שם המוזמן": "name",
    "מוזמן": "name",
    "name": "name",
    "full name": "name",
    "guest": "name",
    "guest name": "name",
    # Email
    "אימייל": "email",
    "מייל": "email",
    'דוא"ל': "email",
    "דואל": "email",
    "email": "email",
    "e-mail": "email",
    "mail": "email",
    # Phone
    "טלפון": "phone",
    "נייד": "phone",
    "פלאפון": "phone",
    "סלולרי": "phone",
    "phone": "phone",
    "mobile": "phone",
    "tel": "phone",
    # Max guests
    "מקסימום נפשות": "max_guests",
    "מקס׳ נפשות": "max_guests",
    "מקס' נפשות": "max_guests",
    "מכסה": "max_guests",
    "נפשות": "max_guests",
    "מספר נפשות": "max_guests",
    "max_guests": "max_guests",
    "max guests": "max_guests",
    "quota": "max_guests",
    "party size": "max_guests",
    # Split counts
    "מגיעים": "attending_count",
    "מגיע": "attending_count",
    "מאשרים": "attending_count",
    "attending": "attending_count",
    "attending_count": "attending_count",
    "לא יודעים": "maybe_count",
    "לא יודע": "maybe_count",
    "אולי": "maybe_count",
    "מתלבטים": "maybe_count",
    "maybe": "maybe_count",
    "maybe_count": "maybe_count",
    "לא מגיעים": "declined_count",
    "לא מגיע": "declined_count",
    "מסרבים": "declined_count",
    "declined": "declined_count",
    "declined_count": "declined_count",
    # Dietary notes
    "הערות תזונה": "dietary_notes",
    "הערות": "dietary_notes",
    "אלרגיות": "dietary_notes",
    "תזונה": "dietary_notes",
    "dietary": "dietary_notes",
    "dietary_notes": "dietary_notes",
    "notes": "dietary_notes",
}

_UNLIMITED_TOKENS = {"ללא הגבלה", "unlimited", "none", "null", "inf", "∞", "-"}
_CELL_REF_RE = re.compile(r"^([A-Za-z]+)")


def _col_letters_to_index(letters: str) -> int:
    idx = 0
    for ch in letters.upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _clean_int_str(raw: str) -> str:
    s = (raw or "").strip()
    if re.match(r"^-?\d+\.0+$", s):
        return s.split(".", 1)[0]
    return s


MAX_UNCOMPRESSED_XML_BYTES = 10 * 1024 * 1024  # 10 MB uncompressed XML cap (ZIP-bomb guard)
MAX_XLSX_COLS = 64


def _read_zip_member_bounded(zf: zipfile.ZipFile, member_name: str) -> bytes:
    info = zf.getinfo(member_name)
    if info.file_size > MAX_UNCOMPRESSED_XML_BYTES:
        raise GuestValidationError(["קובץ ה-Excel חורג מגודל העיבוד המותר."])
    with zf.open(info, "r") as stream:
        data = stream.read(MAX_UNCOMPRESSED_XML_BYTES + 1)
    if len(data) > MAX_UNCOMPRESSED_XML_BYTES:
        raise GuestValidationError(["קובץ ה-Excel חורג מגודל העיבוד המותר."])
    return data


def _parse_xlsx_rows(raw_bytes: bytes) -> List[List[str]]:
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw_bytes))
    except zipfile.BadZipFile:
        raise GuestValidationError(["קובץ ה-Excel (.xlsx) אינו תקין או פגום."])

    with zf:
        names = set(zf.namelist())
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in names:
            try:
                ss_root = ET.fromstring(_read_zip_member_bounded(zf, "xl/sharedStrings.xml"))
                for si in ss_root:
                    if _strip_ns(si.tag) != "si":
                        continue
                    parts: List[str] = []
                    for elem in si.iter():
                        if _strip_ns(elem.tag) == "t" and elem.text:
                            parts.append(elem.text)
                    shared_strings.append("".join(parts))
            except ET.ParseError:
                raise GuestValidationError(["שגיאה בקריאת הטקסטים מקובץ ה-Excel."])

        sheet_path: Optional[str] = None
        if "xl/worksheets/sheet1.xml" in names:
            sheet_path = "xl/worksheets/sheet1.xml"
        else:
            candidates = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
            if candidates:
                sheet_path = candidates[0]
        if not sheet_path:
            raise GuestValidationError(["לא נמצא גיליון נתונים בקובץ ה-Excel."])

        try:
            sheet_root = ET.fromstring(_read_zip_member_bounded(zf, sheet_path))
        except ET.ParseError:
            raise GuestValidationError(["שגיאה בקריאת גיליון הנתונים מקובץ ה-Excel."])

        rows: List[List[str]] = []
        for elem in sheet_root.iter():
            if _strip_ns(elem.tag) != "row":
                continue
            row_cells: Dict[int, str] = {}
            next_col = 0
            for cell in elem:
                if _strip_ns(cell.tag) != "c":
                    continue
                ref = cell.attrib.get("r", "")
                match = _CELL_REF_RE.match(ref)
                col_idx = _col_letters_to_index(match.group(1)) if match else next_col
                if col_idx >= MAX_XLSX_COLS:
                    continue
                next_col = col_idx + 1

                cell_type = cell.attrib.get("t", "")
                value = ""
                if cell_type == "inlineStr":
                    parts = [t.text for t in cell.iter() if _strip_ns(t.tag) == "t" and t.text]
                    value = "".join(parts)
                else:
                    v_text = ""
                    for child in cell:
                        if _strip_ns(child.tag) == "v" and child.text is not None:
                            v_text = child.text
                            break
                    if cell_type == "s":
                        try:
                            value = shared_strings[int(v_text)]
                        except (ValueError, IndexError):
                            value = ""
                    else:
                        value = v_text
                row_cells[col_idx] = value.strip()

            if row_cells:
                max_col = min(max(row_cells.keys()), MAX_XLSX_COLS - 1)
                rows.append([row_cells.get(i, "") for i in range(max_col + 1)])
            else:
                rows.append([])
        return rows


def _parse_csv_rows(raw_bytes: bytes) -> List[List[str]]:
    text: Optional[str] = None
    for enc in ("utf-8-sig", "cp1255", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise GuestValidationError(["לא ניתן לפענח את קידוד קובץ ה-CSV."])

    first_line = text.splitlines()[0] if text.splitlines() else ""
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    return [[cell.strip() for cell in row] for row in reader]


def parse_guest_spreadsheet(filename: str, raw_bytes: bytes) -> List[Tuple[int, Dict[str, Any]]]:
    """
    Parses an uploaded .xlsx or .csv file into a list of (excel_row_number, guest_fields_dict).
    """
    if not raw_bytes:
        raise GuestValidationError(["הקובץ שהועלה ריק."])
    if len(raw_bytes) > MAX_IMPORT_BYTES:
        raise GuestValidationError(["גודל הקובץ חורג מהמותר (מקסימום 2MB)."])

    lower_name = (filename or "").strip().lower()
    if lower_name.endswith(".xlsx"):
        raw_rows = _parse_xlsx_rows(raw_bytes)
    elif lower_name.endswith(".csv"):
        raw_rows = _parse_csv_rows(raw_bytes)
    else:
        raise GuestValidationError(["פורמט קובץ לא נתמך. יש להעלות קובץ Excel (.xlsx) או CSV (.csv)."])

    # Locate the first non-empty row as header
    header_idx: Optional[int] = None
    for idx, row in enumerate(raw_rows):
        if any(cell.strip() for cell in row):
            header_idx = idx
            break
    if header_idx is None:
        raise GuestValidationError(["הקובץ אינו מכיל שורות נתונים."])

    header_row = raw_rows[header_idx]
    col_mapping: Dict[int, str] = {}
    for col_idx, raw_header in enumerate(header_row):
        norm = raw_header.strip().strip('"').strip().lower()
        if norm in _HEADER_MAP:
            col_mapping[col_idx] = _HEADER_MAP[norm]

    if "name" not in col_mapping.values():
        raise GuestValidationError(
            ["לא נמצאה עמודת 'שם' (או 'Name') בשורת הכותרות של הקובץ."]
        )

    parsed: List[Tuple[int, Dict[str, Any]]] = []
    for offset, row in enumerate(raw_rows[header_idx + 1 :], start=header_idx + 2):
        if not any(cell.strip() for cell in row):
            continue
        if len(parsed) >= MAX_IMPORT_ROWS:
            raise GuestValidationError([f"ניתן לייבא עד {MAX_IMPORT_ROWS} מוזמנים בקובץ אחד."])

        fields: Dict[str, Any] = {}
        for col_idx, field_name in col_mapping.items():
            val = row[col_idx].strip() if col_idx < len(row) else ""
            if field_name == "max_guests":
                cleaned = _clean_int_str(val)
                fields["max_guests"] = None if (not cleaned or cleaned.lower() in _UNLIMITED_TOKENS) else cleaned
            elif field_name in ("attending_count", "maybe_count", "declined_count"):
                cleaned = _clean_int_str(val)
                if cleaned != "":
                    fields[field_name] = cleaned
            elif field_name == "phone":
                fields["phone"] = _clean_int_str(val)
            else:
                fields[field_name] = val

        parsed.append((offset, fields))

    if not parsed:
        raise GuestValidationError(["לא נמצאו שורות מוזמנים לייבוא מתחת לשורת הכותרות."])
    return parsed

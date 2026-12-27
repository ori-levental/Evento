"""
Input validation rules for the standalone Core Event Management module (Epic 2).
Zero dependencies on other project modules.
"""

from datetime import date, datetime
from typing import List, Union


class EventValidationError(ValueError):
    """Raised when event input data fails validation rules."""

    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def parse_event_date(raw_date: Union[date, str], errors: List[str]) -> date:
    """Parses a date object or YYYY-MM-DD string, appending to errors if invalid."""
    if isinstance(raw_date, datetime):
        return raw_date.date()
    if isinstance(raw_date, date):
        return raw_date
    if isinstance(raw_date, str) and raw_date.strip():
        try:
            return date.fromisoformat(raw_date.strip())
        except ValueError:
            errors.append("תאריך האירוע אינו תקין (יש להזין בפורמט YYYY-MM-DD).")
            return date.today()
    errors.append("תאריך האירוע הוא שדה חובה.")
    return date.today()


def validate_event_data(
    organizer_id: str,
    name: str,
    event_type: str,
    event_date: Union[date, str],
    expected_attendees: int,
) -> date:
    """
    Validates all required event fields for Scenario 1 & Objective 1.1.
    Returns the parsed `date` object or raises `EventValidationError`.
    """
    errors: List[str] = []

    if not organizer_id or not str(organizer_id).strip():
        errors.append("מזהה מארגן (organizer_id) הוא שדה חובה.")

    if not name or not name.strip():
        errors.append("שם האירוע הוא שדה חובה.")
    elif len(name.strip()) > 120:
        errors.append("שם האירוע יכול להכיל עד 120 תווים.")

    if not event_type or not event_type.strip():
        errors.append("סוג האירוע הוא שדה חובה.")
    elif len(event_type.strip()) > 60:
        errors.append("סוג האירוע יכול להכיל עד 60 תווים.")

    parsed_date = parse_event_date(event_date, errors)

    if not isinstance(expected_attendees, int) or isinstance(expected_attendees, bool) or expected_attendees < 1:
        errors.append("מספר המשתתפים המתוכנן חייב להיות מספר שלם גדול או שווה ל-1.")

    if errors:
        raise EventValidationError(errors)

    return parsed_date


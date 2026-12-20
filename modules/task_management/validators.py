"""
Input validation for Event Task Management (Epic #11).
"""

from datetime import date
from typing import List

from .models import TASK_PRIORITIES, TASK_STATUSES


class TaskValidationError(Exception):
    def __init__(self, errors: List[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_task_data(
    title: str,
    due_date: str = "",
    priority: str = "medium",
    status: str = "todo",
    notes: str = "",
) -> None:
    errors: List[str] = []
    clean_title = (title or "").strip()
    clean_due = (due_date or "").strip()
    clean_priority = (priority or "medium").strip().lower()
    clean_status = (status or "todo").strip().lower()
    clean_notes = (notes or "").strip()

    if not clean_title:
        errors.append("כותרת המשימה היא שדה חובה.")
    elif len(clean_title) > 120:
        errors.append("כותרת המשימה לא יכולה לעלות על 120 תווים.")

    if clean_due:
        try:
            date.fromisoformat(clean_due[:10])
        except ValueError:
            errors.append("תאריך היעד אינו תקין (יש להזין בפורמט YYYY-MM-DD).")

    if clean_priority not in TASK_PRIORITIES:
        errors.append("עדיפות המשימה אינה תקינה.")

    if clean_status not in TASK_STATUSES:
        errors.append("סטטוס המשימה אינו תקין.")

    if len(clean_notes) > 500:
        errors.append("הערות המשימה לא יכולות לעלות על 500 תווים.")

    if errors:
        raise TaskValidationError(errors)

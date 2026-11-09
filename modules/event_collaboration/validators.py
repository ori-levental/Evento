"""
Validation rules for the standalone Event Collaboration module (Epic 10).
Zero dependencies on other project modules.
"""

import re
from typing import List

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
ALLOWED_ROLES = {"co_organizer", "viewer"}


class CollaborationValidationError(ValueError):
    """Raised when collaboration input fails validation."""

    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_collaboration_data(
    event_id: str,
    owner_organizer_id: str,
    collaborator_email: str,
    role: str = "co_organizer",
) -> None:
    """
    Validates inputs for sharing an event with a collaborator.
    """
    errors: List[str] = []

    if not event_id or not str(event_id).strip():
        errors.append("מזהה אירוע (event_id) הוא שדה חובה.")

    if not owner_organizer_id or not str(owner_organizer_id).strip():
        errors.append("מזהה בעל האירוע (owner_organizer_id) הוא שדה חובה.")

    if not collaborator_email or not EMAIL_REGEX.match(collaborator_email.strip()):
        errors.append("כתובת האימייל של המארגן השותף אינה תקינה.")

    if (
        owner_organizer_id
        and collaborator_email
        and owner_organizer_id.strip().lower() == collaborator_email.strip().lower()
    ):
        errors.append("בעל האירוע אינו יכול להוסיף את עצמו כשותף.")

    if role not in ALLOWED_ROLES:
        errors.append(f"תפקיד השותף אינו תקין. ערכים מותרים: {', '.join(sorted(ALLOWED_ROLES))}.")

    if errors:
        raise CollaborationValidationError(errors)


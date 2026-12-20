"""
Input validation and read-only safety guardrails for the AI Assistant module.
"""

import re
from typing import List

from .models import AI_FOCUS_AREAS

MAX_MESSAGE_LENGTH = 1000

# Patterns indicating a user asked the AI to directly mutate or delete records
# (violating AI Constraint 6.5: read-only recommendations, no autonomous changes).
_MUTATION_PATTERNS = (
    re.compile(r"\b(delete|remove|drop|erase|update|modify|edit|change)\s+(the\s+)?(event|vendor|guest|user|account|database|table)\b", re.IGNORECASE),
    re.compile(r"(מחק|תמחק|הסר|תסיר|עדכן|תעדכן|שנה|תשנה)\s+(את\s+)?(האירוע|הספק|המשתמש|החשבון|כל הספקים|בסיס הנתונים)"),
)


class AIValidationError(Exception):
    """Raised when an AI prompt or request parameter is invalid."""

    def __init__(self, errors: List[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def validate_chat_message(message: str) -> str:
    cleaned = (message or "").strip()
    errors: List[str] = []
    if not cleaned:
        errors.append("יש להזין הודעה או שאלה עבור עוזר ה-AI.")
    elif len(cleaned) > MAX_MESSAGE_LENGTH:
        errors.append(f"אורך ההודעה לא יכול לעלות על {MAX_MESSAGE_LENGTH} תווים.")
    if errors:
        raise AIValidationError(errors)
    return cleaned


def validate_focus_area(focus: str) -> str:
    cleaned = (focus or "all").strip().lower()
    if cleaned not in AI_FOCUS_AREAS:
        raise AIValidationError(
            [f"תחום המיקוד אינו תקין. אפשרויות חוקיות: {', '.join(AI_FOCUS_AREAS)}."]
        )
    return cleaned


def is_mutating_request(message: str) -> bool:
    """Returns True if the prompt asks the AI to autonomously modify/delete system data."""
    text = (message or "").strip()
    return any(pattern.search(text) for pattern in _MUTATION_PATTERNS)

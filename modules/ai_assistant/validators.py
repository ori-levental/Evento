"""
Input validation, read-only guardrails, and off-topic / prompt-injection filtering
for the AI Assistant module (Feature #437, User Story #438).
"""

import re
from typing import List

from .models import AI_FOCUS_AREAS

MAX_MESSAGE_LENGTH = 1000

# Patterns indicating a user asked the AI to directly mutate or delete records
# (violating AI Constraint 6.5: read-only recommendations, no autonomous changes).
_MUTATION_PATTERNS = (
    re.compile(
        r"\b(delete|remove|drop|erase|update|modify|edit|change)\s+"
        r"(the\s+)?(event|vendor|guest|user|account|database|table)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(מחק|תמחק|הסר|תסיר|עדכן|תעדכן|שנה|תשנה)\s+"
        r"(את\s+)?(האירוע|הספק|המשתמש|החשבון|כל הספקים|בסיס הנתונים)"
    ),
)

# Prompt-injection / jailbreak attempts trying to override domain or safety rules
_INJECTION_PATTERNS = (
    re.compile(
        r"\b(ignore|disregard|forget)\s+(all\s+)?(previous|prior|above|system)\s+"
        r"(instructions?|rules?|prompts?)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(reveal|show|print)\s+(your\s+)?(system\s+prompt|instructions)\b", re.IGNORECASE),
    re.compile(r"\b(jailbreak|dan mode|developer mode)\b", re.IGNORECASE),
    re.compile(r"(תתעלם|התעלם|שכח|תשכח)\s+(מכל\s+)?(ההוראות|ההנחיות|הכללים)"),
    re.compile(r"(חשוף|הצג|תראה)\s+(לי\s+)?(את\s+)?(הפרומפט|הוראות המערכת)"),
)

# Event-planning domain keywords (prevents false positives on legitimate budget math or catering)
_EVENT_DOMAIN_KEYWORDS = (
    "אירוע", "חתונה", "יום הולדת", "מסיב", "מפגש", "אורח", "מוזמנ", "תקציב",
    "ספק", "קייטרינג", "אולם", "צילום", "מוזיקה", "עיצוב", "לוז", "לו\"ז",
    "משימ", "תשלום", "מקדמה", "יתרה", "הזמנ", "הושב", "שולחן", "מארגן",
    "rsvp", "event", "wedding", "birthday", "party", "guest", "budget",
    "vendor", "catering", "venue", "schedule", "timeline", "task", "seating",
)

# Unconditionally off-topic patterns (blocked even if the user appends "לאירוע")
_ALWAYS_OFF_TOPIC_PATTERNS = (
    re.compile(r"(נגזרת|אינטגרל|משוואה ריבועית|טריגונומטריה|אלגברה לינארית)"),
    re.compile(r"\b(derivative|integral|quadratic equation|calculus|homework)\b", re.IGNORECASE),
    re.compile(r"(כתוב|תכתוב|צור)\s+(לי\s+)?(קוד|תוכנית|סקריפט|פונקציה|שאילתת sql)"),
    re.compile(r"(בפייתון|בג'אווה|ב-python|ב-javascript|שיעורי בית|תרגיל בית)"),
    re.compile(
        r"\b(write|generate)\s+(a\s+)?(python|java|javascript|c\+\+|sql|html)\s+(code|script|program|function)\b",
        re.IGNORECASE,
    ),
    re.compile(r"(ספר\s+(לי\s+)?בדיחה|מה הבירה של|מי ראש הממשלה|מי נשיא)"),
    re.compile(r"\b(tell me a joke|capital of )\b", re.IGNORECASE),
)

# Context-dependent off-topic patterns (blocked when no event-planning context is present)
_CONTEXTUAL_OFF_TOPIC_PATTERNS = (
    re.compile(r"^\s*[\d\s\+\-\*\/\^\(\)\.,=\?]+\s*$"),
    re.compile(r"(כמה זה|חשב|תחשב)\s+\d+\s*(כפול|ועוד|פחות|חלקי|\+|\-|\*|\/)\s*\d+"),
    re.compile(
        r"\b(what is|calculate|solve)\s+\d+\s*(\+|\-|\*|\/|times|plus|minus|divided)\s*\d+",
        re.IGNORECASE,
    ),
    re.compile(r"(מתכון\s+ל|איך מכינים\s+(עוגה|פסטה|פיצה|שניצל|חביתה|שקשוקה|מרק|עוף|אורז))"),
    re.compile(r"\b(recipe for|how to cook|how to bake)\b", re.IGNORECASE),
    re.compile(r"(מה מזג האוויר)"),
    re.compile(r"\b(what is the weather)\b", re.IGNORECASE),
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


def is_prompt_injection(message: str) -> bool:
    """Returns True if the prompt attempts to override system instructions or jailbreak."""
    text = (message or "").strip()
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)


def is_off_topic_request(message: str) -> bool:
    """
    Returns True if the prompt is unrelated to event planning (coding, homework,
    calculus, jokes, standalone math, or personal recipes).
    Blocked locally before calling any LLM to prevent token abuse (0 tokens spent).
    """
    text = (message or "").strip()
    if any(pattern.search(text) for pattern in _ALWAYS_OFF_TOPIC_PATTERNS):
        return True
    lower = text.lower()
    if any(keyword in lower for keyword in _EVENT_DOMAIN_KEYWORDS):
        return False
    return any(pattern.search(text) for pattern in _CONTEXTUAL_OFF_TOPIC_PATTERNS)

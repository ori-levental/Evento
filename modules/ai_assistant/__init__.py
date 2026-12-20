"""
Standalone Context-Aware AI Planning Assistant package
(Epics #31 & #116, Feature #437, User Story #438).
Zero dependencies on other project modules.
"""

from .engine import ContextAwareRuleEngine, GeminiRestClient, LLMClient
from .models import AI_FOCUS_AREAS, AI_ROLES, ChatMessage, EventPlanningContext
from .repository import AIRepository, SQLiteAIRepository
from .service import AIAssistantService, AccessChecker, ContextProvider, AIPermissionError, AIRateLimitError
from .validators import (
    AIValidationError,
    is_mutating_request,
    is_off_topic_request,
    is_prompt_injection,
    validate_chat_message,
    validate_focus_area,
)

__all__ = [
    "AI_ROLES",
    "AI_FOCUS_AREAS",
    "ChatMessage",
    "EventPlanningContext",
    "AIRepository",
    "SQLiteAIRepository",
    "LLMClient",
    "GeminiRestClient",
    "ContextAwareRuleEngine",
    "AccessChecker",
    "ContextProvider",
    "AIPermissionError",
    "AIRateLimitError",
    "AIAssistantService",
    "AIValidationError",
    "is_mutating_request",
    "is_off_topic_request",
    "is_prompt_injection",
    "validate_chat_message",
    "validate_focus_area",
]

"""
Business logic for the standalone Context-Aware AI Planning Assistant module.

Access control (`access_checker`) and live event context (`context_provider`) are
injected by the unified gateway, preserving Zero Backend Coupling.
"""

import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from .engine import ContextAwareRuleEngine, GeminiRestClient, LLMClient
from .models import ChatMessage, EventPlanningContext
from .repository import AIRepository
from .validators import AIValidationError, is_mutating_request, validate_chat_message, validate_focus_area

AccessChecker = Callable[[str, str], Optional[str]]
ContextProvider = Callable[[str], Optional[Dict[str, Any]]]


class AIPermissionError(Exception):
    """Raised when a user lacks permission to access or clear an event's AI assistant."""


def _deny_all(event_id: str, user_id: str) -> Optional[str]:
    return None


def _empty_context(event_id: str) -> Optional[Dict[str, Any]]:
    return None


class AIAssistantService:
    def __init__(
        self,
        repository: Optional[AIRepository] = None,
        access_checker: Optional[AccessChecker] = None,
        context_provider: Optional[ContextProvider] = None,
        llm_client: Optional[LLMClient] = None,
    ) -> None:
        self.repository = repository or AIRepository()
        self.access_checker = access_checker or _deny_all
        self.context_provider = context_provider or _empty_context
        self.llm_client = llm_client if llm_client is not None else GeminiRestClient()
        self.rule_engine = ContextAwareRuleEngine()

    def _require(self, event_id: str, user_id: str, need: str) -> None:
        if not event_id or not str(event_id).strip():
            raise AIValidationError(["מזהה אירוע (event_id) הוא שדה חובה."])
        if not user_id or not str(user_id).strip():
            raise AIPermissionError("יש להתחבר כדי להשתמש בעוזר ה-AI.")
        level = self.access_checker(event_id.strip(), user_id.strip().lower())
        if level is None:
            raise AIPermissionError("אין לך הרשאה לגשת לעוזר ה-AI של אירוע זה.")
        if need == "edit" and level != "edit":
            raise AIPermissionError("יש לך הרשאת צפייה בלבד – לא ניתן למחוק את היסטוריית הצ'אט.")

    def _load_context(self, event_id: str) -> EventPlanningContext:
        raw = self.context_provider(event_id.strip())
        return EventPlanningContext.from_dict(event_id.strip(), raw)

    def get_history(self, event_id: str, user_id: str, limit: int = 50) -> Tuple[List[ChatMessage], Dict[str, Any]]:
        self._require(event_id, user_id, "view")
        clean_id = event_id.strip()
        context = self._load_context(clean_id)
        messages = self.repository.list_by_event(clean_id, limit=limit)
        return messages, context.to_summary_dict()

    def send_message(
        self,
        event_id: str,
        user_id: str,
        message: str,
    ) -> Tuple[ChatMessage, ChatMessage, Dict[str, Any]]:
        self._require(event_id, user_id, "view")
        cleaned_prompt = validate_chat_message(message)
        clean_id = event_id.strip()
        clean_user = user_id.strip().lower()

        context = self._load_context(clean_id)
        history = self.repository.list_by_event(clean_id, limit=20)

        user_msg = ChatMessage(
            message_id=str(uuid.uuid4()),
            event_id=clean_id,
            user_id=clean_user,
            role="user",
            content=cleaned_prompt,
            source="user",
            created_at=datetime.utcnow(),
        )
        self.repository.save_message(user_msg)

        # Always enforce read-only guardrail locally before invoking any external LLM
        reply_text: Optional[str] = None
        source = "context_engine"
        if not is_mutating_request(cleaned_prompt) and self.llm_client is not None:
            reply_text = self.llm_client(cleaned_prompt, context, history)
            if reply_text:
                source = "gemini"

        if not reply_text:
            reply_text = self.rule_engine.reply(cleaned_prompt, context)
            source = "context_engine"

        assistant_msg = ChatMessage(
            message_id=str(uuid.uuid4()),
            event_id=clean_id,
            user_id="evento-ai",
            role="assistant",
            content=reply_text,
            source=source,
            created_at=datetime.utcnow(),
        )
        self.repository.save_message(assistant_msg)
        return user_msg, assistant_msg, context.to_summary_dict()

    def generate_recommendations(
        self,
        event_id: str,
        user_id: str,
        focus: str = "all",
    ) -> Tuple[ChatMessage, Dict[str, List[str]], Dict[str, Any]]:
        self._require(event_id, user_id, "view")
        clean_focus = validate_focus_area(focus)
        clean_id = event_id.strip()

        context = self._load_context(clean_id)
        structured = self.rule_engine.build_structured_recommendations(context)
        formatted = self.rule_engine.format_recommendations(context, focus=clean_focus)

        assistant_msg = ChatMessage(
            message_id=str(uuid.uuid4()),
            event_id=clean_id,
            user_id="evento-ai",
            role="assistant",
            content=formatted,
            source="context_engine",
            created_at=datetime.utcnow(),
        )
        self.repository.save_message(assistant_msg)
        return assistant_msg, structured, context.to_summary_dict()

    def clear_history(self, event_id: str, user_id: str) -> int:
        self._require(event_id, user_id, "edit")
        return self.repository.clear_by_event(event_id.strip())

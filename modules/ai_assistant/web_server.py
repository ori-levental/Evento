"""
JSON API for the standalone Context-Aware AI Planning Assistant module (/api/ai/*).
Pure routing function used by the unified gateway in modules/user_accounts/web_server.py.
"""

import os
import sys
from http import HTTPStatus
from typing import Any, Dict, Optional, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from modules.ai_assistant.engine import LLMClient
from modules.ai_assistant.models import ChatMessage
from modules.ai_assistant.repository import AIRepository, SQLiteAIRepository
from modules.ai_assistant.service import (
    AIAssistantService,
    AIPermissionError,
    AIRateLimitError,
    AccessChecker,
    ContextProvider,
)
from modules.ai_assistant.validators import AIValidationError


def serialize_message(msg: ChatMessage) -> Dict[str, Any]:
    return {
        "message_id": msg.message_id,
        "event_id": msg.event_id,
        "user_id": msg.user_id,
        "role": msg.role,
        "content": msg.content,
        "source": msg.source,
        "created_at": msg.created_at.isoformat(),
    }


class AIAssistantAppContext:
    def __init__(
        self,
        repository: Optional[AIRepository] = None,
        access_checker: Optional[AccessChecker] = None,
        context_provider: Optional[ContextProvider] = None,
        llm_client: Optional[LLMClient] = None,
    ) -> None:
        self.repository = repository or SQLiteAIRepository("evento_ai.db")
        self.service = AIAssistantService(
            repository=self.repository,
            access_checker=access_checker,
            context_provider=context_provider,
            llm_client=llm_client,
        )


def handle_api_request(
    ctx: AIAssistantAppContext,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    body: Dict[str, Any],
    user_id: str = "",
) -> Tuple[int, Dict[str, Any]]:
    """Routes /api/ai/* requests. `user_id` is the authenticated user's email."""
    try:
        if method == "GET" and path == "/api/ai/history":
            messages, context_summary = ctx.service.get_history(
                event_id=query_params.get("event_id", ""),
                user_id=user_id,
            )
            return HTTPStatus.OK, {
                "ok": True,
                "messages": [serialize_message(m) for m in messages],
                "context": context_summary,
            }

        if method == "POST" and path == "/api/ai/chat":
            user_msg, assistant_msg, context_summary = ctx.service.send_message(
                event_id=body.get("event_id", ""),
                user_id=user_id,
                message=body.get("message", ""),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "user_message": serialize_message(user_msg),
                "assistant_message": serialize_message(assistant_msg),
                "context": context_summary,
            }

        if method == "POST" and path == "/api/ai/recommendations":
            assistant_msg, recommendations, context_summary = ctx.service.generate_recommendations(
                event_id=body.get("event_id", ""),
                user_id=user_id,
                focus=body.get("focus", "all"),
            )
            return HTTPStatus.OK, {
                "ok": True,
                "assistant_message": serialize_message(assistant_msg),
                "recommendations": recommendations,
                "context": context_summary,
            }

        if method == "POST" and path == "/api/ai/clear":
            deleted_count = ctx.service.clear_history(
                event_id=body.get("event_id", ""),
                user_id=user_id,
            )
            return HTTPStatus.OK, {
                "ok": True,
                "deleted_count": deleted_count,
                "message": "היסטוריית הצ'אט נוקתה.",
            }

        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}

    except AIValidationError as exc:
        return HTTPStatus.BAD_REQUEST, {
            "ok": False,
            "error": "; ".join(exc.errors),
            "errors": exc.errors,
        }
    except AIPermissionError as exc:
        status = HTTPStatus.UNAUTHORIZED if not user_id else HTTPStatus.FORBIDDEN
        return status, {"ok": False, "error": str(exc)}
    except AIRateLimitError as exc:
        return HTTPStatus.TOO_MANY_REQUESTS, {"ok": False, "error": str(exc)}

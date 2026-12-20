"""
JSON API for Event Task Management (/api/tasks/*).
"""

import os
import sys
from http import HTTPStatus
from typing import Any, Dict, Optional, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from modules.task_management.models import EventTask
from modules.task_management.repository import SQLiteTaskRepository, TaskRepository
from modules.task_management.service import (
    AccessChecker,
    TaskManagementService,
    TaskNotFoundError,
    TaskPermissionError,
)
from modules.task_management.validators import TaskValidationError


def serialize_task(t: EventTask) -> Dict[str, Any]:
    return {
        "task_id": t.task_id,
        "event_id": t.event_id,
        "created_by": t.created_by,
        "title": t.title,
        "due_date": t.due_date,
        "priority": t.priority,
        "status": t.status,
        "notes": t.notes,
        "created_at": t.created_at.isoformat(),
        "updated_at": t.updated_at.isoformat(),
    }


class TaskManagementAppContext:
    def __init__(
        self,
        repository: Optional[TaskRepository] = None,
        access_checker: Optional[AccessChecker] = None,
    ) -> None:
        self.repository = repository or SQLiteTaskRepository("evento_tasks.db")
        self.service = TaskManagementService(self.repository, access_checker)


_FIELDS = ("title", "due_date", "priority", "status", "notes")


def handle_api_request(
    ctx: TaskManagementAppContext,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    body: Dict[str, Any],
    user_id: str = "",
) -> Tuple[int, Dict[str, Any]]:
    try:
        if method == "GET" and path == "/api/tasks":
            tasks = ctx.service.list_tasks(
                event_id=query_params.get("event_id", ""),
                user_id=user_id,
                status=query_params.get("status") or None,
            )
            return HTTPStatus.OK, {
                "ok": True,
                "tasks": [serialize_task(t) for t in tasks],
                "summary": ctx.service.summary(tasks),
            }

        if method == "POST" and path == "/api/tasks/create":
            task = ctx.service.add_task(
                event_id=body.get("event_id", ""),
                user_id=user_id,
                **{k: body.get(k) for k in _FIELDS if k in body},
            )
            return HTTPStatus.CREATED, {
                "ok": True,
                "message": "המשימה נוספה בהצלחה!",
                "task": serialize_task(task),
            }

        if method == "POST" and path == "/api/tasks/update":
            task = ctx.service.update_task(
                task_id=body.get("task_id", ""),
                user_id=user_id,
                **{k: body.get(k) for k in _FIELDS if k in body},
            )
            return HTTPStatus.OK, {
                "ok": True,
                "message": "המשימה עודכנה.",
                "task": serialize_task(task),
            }

        if method == "POST" and path == "/api/tasks/delete":
            ctx.service.delete_task(task_id=body.get("task_id", ""), user_id=user_id)
            return HTTPStatus.OK, {"ok": True, "message": "המשימה נמחקה."}

        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "נתיב API לא נמצא."}

    except TaskValidationError as exc:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "; ".join(exc.errors), "errors": exc.errors}
    except TaskNotFoundError as exc:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": str(exc)}
    except TaskPermissionError as exc:
        status = HTTPStatus.UNAUTHORIZED if not user_id else HTTPStatus.FORBIDDEN
        return status, {"ok": False, "error": str(exc)}

"""
Business logic for Event Task Management (Epic #11).
Access control is injected via `access_checker` for Zero Backend Coupling.
"""

import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from .models import TASK_STATUSES, EventTask
from .repository import TaskRepository
from .validators import TaskValidationError, validate_task_data

AccessChecker = Callable[[str, str], Optional[str]]


class TaskNotFoundError(Exception):
    """Raised when a requested task does not exist."""


class TaskPermissionError(Exception):
    """Raised when a user lacks permission to view or edit an event's tasks."""


def _deny_all(event_id: str, user_id: str) -> Optional[str]:
    return None


class TaskManagementService:
    def __init__(
        self,
        repository: Optional[TaskRepository] = None,
        access_checker: Optional[AccessChecker] = None,
    ) -> None:
        self.repository = repository or TaskRepository()
        self.access_checker = access_checker or _deny_all

    def _require(self, event_id: str, user_id: str, need: str) -> None:
        if not event_id or not str(event_id).strip():
            raise TaskValidationError(["מזהה אירוע (event_id) הוא שדה חובה."])
        if not user_id or not str(user_id).strip():
            raise TaskPermissionError("יש להתחבר כדי לנהל משימות.")
        level = self.access_checker(event_id.strip(), user_id.strip().lower())
        if level is None:
            raise TaskPermissionError("אין לך הרשאה לגשת למשימות אירוע זה.")
        if need == "edit" and level != "edit":
            raise TaskPermissionError("יש לך הרשאת צפייה בלבד – לא ניתן לערוך משימות באירוע זה.")

    def _get_checked(self, task_id: str, user_id: str, need: str) -> EventTask:
        task = self.repository.get_by_id(task_id or "")
        if task is None:
            raise TaskNotFoundError("המשימה המבוקשת לא נמצאה.")
        self._require(task.event_id, user_id, need)
        return task

    def add_task(self, event_id: str, user_id: str, **fields: Any) -> EventTask:
        self._require(event_id, user_id, "edit")
        title = str(fields.get("title") or "")
        due_date = str(fields.get("due_date") or "").strip()
        priority = str(fields.get("priority") or "medium").strip().lower()
        status = str(fields.get("status") or "todo").strip().lower()
        notes = str(fields.get("notes") or "")
        validate_task_data(title=title, due_date=due_date, priority=priority, status=status, notes=notes)
        now = datetime.utcnow()
        task = EventTask(
            task_id=str(uuid.uuid4()),
            event_id=event_id.strip(),
            created_by=user_id.strip().lower(),
            title=title.strip(),
            due_date=due_date,
            priority=priority,
            status=status,
            notes=notes.strip(),
            created_at=now,
            updated_at=now,
        )
        return self.repository.save_task(task)

    def update_task(self, task_id: str, user_id: str, **changes: Any) -> EventTask:
        task = self._get_checked(task_id, user_id, "edit")
        title = str(changes["title"]) if changes.get("title") is not None else task.title
        due_date = str(changes["due_date"]).strip() if changes.get("due_date") is not None else task.due_date
        priority = (
            str(changes["priority"]).strip().lower()
            if changes.get("priority") is not None
            else task.priority
        )
        status = (
            str(changes["status"]).strip().lower()
            if changes.get("status") is not None
            else task.status
        )
        notes = str(changes["notes"]) if changes.get("notes") is not None else task.notes
        validate_task_data(title=title, due_date=due_date, priority=priority, status=status, notes=notes)
        task.title = title.strip()
        task.due_date = due_date
        task.priority = priority
        task.status = status
        task.notes = notes.strip()
        task.updated_at = datetime.utcnow()
        return self.repository.save_task(task)

    def delete_task(self, task_id: str, user_id: str) -> bool:
        self._get_checked(task_id, user_id, "edit")
        return self.repository.delete_task(task_id)

    def list_tasks(
        self,
        event_id: str,
        user_id: str,
        status: Optional[str] = None,
    ) -> List[EventTask]:
        self._require(event_id, user_id, "view")
        if status and status not in TASK_STATUSES:
            raise TaskValidationError(["סטטוס הסינון אינו תקין."])
        return self.repository.list_by_event(event_id.strip(), status or None)

    @staticmethod
    def summary(tasks: List[EventTask]) -> Dict[str, Any]:
        total = len(tasks)
        done = sum(1 for t in tasks if t.status == "done")
        in_progress = sum(1 for t in tasks if t.status == "in_progress")
        todo = sum(1 for t in tasks if t.status == "todo")
        return {
            "total_tasks": total,
            "todo": todo,
            "in_progress": in_progress,
            "done": done,
            "completion_pct": round((done / total) * 100) if total else 0,
        }

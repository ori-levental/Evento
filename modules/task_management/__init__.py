"""
Standalone Event Task Management package (Epic #11, User Scenario 3).
Zero dependencies on other project modules.
"""

from .models import TASK_PRIORITIES, TASK_STATUSES, EventTask
from .repository import SQLiteTaskRepository, TaskRepository
from .service import (
    AccessChecker,
    TaskManagementService,
    TaskNotFoundError,
    TaskPermissionError,
)
from .validators import TaskValidationError, validate_task_data

__all__ = [
    "TASK_STATUSES",
    "TASK_PRIORITIES",
    "EventTask",
    "TaskRepository",
    "SQLiteTaskRepository",
    "AccessChecker",
    "TaskManagementService",
    "TaskNotFoundError",
    "TaskPermissionError",
    "TaskValidationError",
    "validate_task_data",
]

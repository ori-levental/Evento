"""
Domain models for Event Task Management (Epic #11).
"""

from dataclasses import dataclass, field
from datetime import datetime

TASK_STATUSES = ("todo", "in_progress", "done")
TASK_PRIORITIES = ("low", "medium", "high")


@dataclass
class EventTask:
    task_id: str
    event_id: str
    created_by: str
    title: str
    due_date: str = ""
    priority: str = "medium"
    status: str = "todo"
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

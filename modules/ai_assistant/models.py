"""
Domain models for the standalone Context-Aware AI Planning Assistant module.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Dict, List, Optional

AI_ROLES = ("user", "assistant")
AI_FOCUS_AREAS = ("all", "tasks", "budget", "vendors", "timeline")


@dataclass
class ChatMessage:
    message_id: str
    event_id: str
    user_id: str
    role: str
    content: str
    source: str = "context_engine"
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class EventPlanningContext:
    """Read-only snapshot of an event injected by the unified gateway."""

    event_id: str
    name: str = "האירוע שלך"
    event_type: str = "Other"
    event_date: str = ""
    expected_attendees: int = 0
    vendor_count: int = 0
    vendor_categories: List[str] = field(default_factory=list)
    total_quoted: float = 0.0
    total_paid: float = 0.0
    balance_due: float = 0.0
    collaborator_count: int = 0

    def days_until_event(self, today: Optional[date] = None) -> Optional[int]:
        if not self.event_date:
            return None
        try:
            target = date.fromisoformat(self.event_date[:10])
        except ValueError:
            return None
        ref = today or date.today()
        return (target - ref).days

    def to_summary_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "name": self.name,
            "event_type": self.event_type,
            "event_date": self.event_date,
            "days_until_event": self.days_until_event(),
            "expected_attendees": self.expected_attendees,
            "vendor_count": self.vendor_count,
            "vendor_categories": list(self.vendor_categories),
            "total_quoted": round(float(self.total_quoted), 2),
            "total_paid": round(float(self.total_paid), 2),
            "balance_due": round(float(self.balance_due), 2),
            "collaborator_count": self.collaborator_count,
        }

    @classmethod
    def from_dict(cls, event_id: str, raw: Optional[Dict[str, Any]]) -> "EventPlanningContext":
        data = raw or {}
        categories = data.get("vendor_categories") or []
        return cls(
            event_id=event_id,
            name=str(data.get("name") or "האירוע שלך"),
            event_type=str(data.get("event_type") or "Other"),
            event_date=str(data.get("event_date") or ""),
            expected_attendees=int(data.get("expected_attendees") or 0),
            vendor_count=int(data.get("vendor_count") or 0),
            vendor_categories=[str(c) for c in categories],
            total_quoted=float(data.get("total_quoted") or 0.0),
            total_paid=float(data.get("total_paid") or 0.0),
            balance_due=float(data.get("balance_due") or 0.0),
            collaborator_count=int(data.get("collaborator_count") or 0),
        )

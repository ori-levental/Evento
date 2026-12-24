"""
Data models for the standalone Vendor Management module.
Zero dependencies on other project modules.
"""

from dataclasses import dataclass, field
from datetime import datetime

VENDOR_CATEGORIES = ("Venue", "Catering", "Photography", "Music", "Decoration", "Other")
PAYMENT_STATUSES = ("not_paid", "deposit_paid", "fully_paid")


@dataclass
class Vendor:
    """
    A supplier attached to a single event (catering, photographer, DJ, venue...).
    - event_id: the event this vendor belongs to (decoupled string ID)
    - created_by: e-mail of the organizer who added the vendor
    - quoted_price / deposit: amounts in ILS (0 = no quote yet)
    - payment_status: one of PAYMENT_STATUSES
    """
    vendor_id: str
    event_id: str
    created_by: str
    name: str
    category: str
    phone: str = ""
    email: str = ""
    notes: str = ""
    quoted_price: float = 0.0
    deposit: float = 0.0
    payment_status: str = "not_paid"
    is_selected: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def amount_paid(self) -> float:
        if self.payment_status == "fully_paid":
            return self.quoted_price
        if self.payment_status == "deposit_paid":
            return min(self.deposit, self.quoted_price) if self.quoted_price else self.deposit
        return 0.0

    @property
    def balance_due(self) -> float:
        return max(self.quoted_price - self.amount_paid, 0.0)

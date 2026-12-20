"""
Shared helpers for Stage 5 (שלב ה') Playwright System / Integration E2E tests.
"""

import os
import secrets
from datetime import date, timedelta
from typing import Tuple

BASE_URL = os.environ.get("EVENTO_E2E_URL", "http://localhost:8080").rstrip("/")


def unique_email(prefix: str = "e2e") -> str:
    return f"{prefix}.{secrets.token_hex(4)}@example.com"


def strong_password() -> str:
    return f"Evt{secrets.token_hex(4)}!9A"


def future_event_date(days: int = 30) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def register_and_login_ui(page, prefix: str = "e2e") -> Tuple[str, str]:
    email = unique_email(prefix)
    pw = strong_password()
    page.goto(BASE_URL, wait_until="networkidle")
    page.click("#tab-register")
    page.fill("#reg-first-name", "Israel")
    page.fill("#reg-last-name", "Israeli")
    page.fill("#reg-email", email)
    page.fill("#reg-password", pw)
    page.fill("#reg-confirm-password", pw)
    page.click("#register-form button[type='submit']")
    page.wait_for_selector("#alert-box.success", timeout=10000)

    page.fill("#login-email", email)
    page.fill("#login-password", pw)
    page.click("#login-form button[type='submit']")
    page.wait_for_selector("#events-dashboard-view:not(.hidden)", timeout=10000)
    return email, pw


def create_event_ui(page, name: str = "חתונת בדיקה", event_type: str = "Wedding", attendees: int = 120) -> None:
    page.click("#events-dashboard-view button:has-text('יצירת אירוע חדש')")
    page.wait_for_selector("#event-form-view:not(.hidden)", timeout=10000)
    page.fill("#event-name", name)
    page.select_option("#event-type", event_type)
    page.fill("#event-date", future_event_date(30))
    page.fill("#event-attendees", str(attendees))
    page.click("#event-form button[type='submit']")
    page.wait_for_selector("#events-dashboard-view:not(.hidden)", timeout=10000)
    page.wait_for_selector(f"#events-grid:has-text('{name}')", timeout=10000)

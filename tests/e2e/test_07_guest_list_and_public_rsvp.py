"""E2E Test 07: Guest Management & Public RSVP Portal without login (Epics #1 & #21)."""

import re
from playwright.sync_api import sync_playwright

from helpers import create_event_ui, register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        register_and_login_ui(page, prefix="tc07")
        create_event_ui(page, name="חתונת RSVP", event_type="Wedding", attendees=100)
        page.click("#events-grid .event-card.ev-card")
        page.wait_for_selector("#top-subbar button[data-event-tab='guests']", timeout=10000)
        page.click("#top-subbar button[data-event-tab='guests']")
        page.wait_for_selector("#guests-section:not(.hidden)", timeout=10000)

        page.click("#guest-add-btn")
        page.fill("#guest-name", "שרה לוי")
        page.fill("#guest-email", "sara.e2e@example.com")
        page.fill("#guest-max-guests", "5")
        page.click("#guest-save-btn")
        page.wait_for_selector("#guests-list:has-text('שרה לוי')", timeout=10000)

        # Extract public RSVP link via alert message
        page.click("#guests-list button[data-action='copy-rsvp']")
        alert_text = page.locator("#alert-box").inner_text()
        match = re.search(r"(https?://\S+\?rsvp=\S+)", alert_text)
        assert match, f"RSVP link not found in alert: {alert_text}"
        rsvp_url = match.group(1)

        # Open RSVP portal in a fresh unauthenticated context and submit partial split response:
        # 3 attending, 1 maybe, 0 declined (4 <= max 5, 1 left unanswered)
        guest_ctx = browser.new_context()
        guest_page = guest_ctx.new_page()
        guest_page.goto(rsvp_url, wait_until="networkidle")
        guest_page.wait_for_selector("#rsvp-view:not(.hidden)", timeout=10000)
        guest_page.wait_for_selector("#rsvp-guest-name:has-text('שרה לוי')", timeout=10000)
        guest_page.fill("#rsvp-attending-count", "3")
        guest_page.fill("#rsvp-maybe-count", "1")
        guest_page.fill("#rsvp-declined-count", "0")
        guest_page.fill("#rsvp-public-dietary", "צמחוני")
        guest_page.click("#rsvp-public-form button[type='submit']")
        guest_page.wait_for_selector("#alert-box.success", timeout=10000)
        guest_ctx.close()

        # Reload organizer guest list -> confirmed headcount should be 3
        page.reload(wait_until="networkidle")
        page.click("#events-grid .event-card.ev-card")
        page.wait_for_selector("#top-subbar button[data-event-tab='guests']", timeout=10000)
        page.click("#top-subbar button[data-event-tab='guests']")
        page.wait_for_function("() => document.getElementById('gs-headcount').innerText.trim() === '3'", timeout=10000)
        assert page.locator("#gs-headcount").inner_text().strip() == "3"
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_07_guest_list_and_public_rsvp")

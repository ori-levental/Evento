"""E2E Test 05: Multi-event isolation (Objective 1.1) – create two events, delete one, keep the other."""

from playwright.sync_api import sync_playwright

from helpers import create_event_ui, register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        register_and_login_ui(page, prefix="tc05")
        create_event_ui(page, name="אירוע א נשאר", event_type="Party", attendees=50)
        create_event_ui(page, name="אירוע ב למחיקה", event_type="Other", attendees=30)

        card_b = page.locator(".event-card", has_text="אירוע ב למחיקה")
        card_b.locator("button:has-text('מחק')").click()
        page.wait_for_selector("#confirm-modal:not(.hidden)", timeout=10000)
        page.click("#confirm-modal-ok")
        page.wait_for_selector("#alert-box.success", timeout=10000)
        grid_text = page.locator("#events-grid").inner_text()
        assert "אירוע א נשאר" in grid_text
        assert "אירוע ב למחיקה" not in grid_text
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_05_edit_and_delete_event")

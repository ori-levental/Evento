"""E2E Test 08: Event Task Management – create task, mark done, verify 100% progress."""

from playwright.sync_api import sync_playwright

from helpers import create_event_ui, register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        register_and_login_ui(page, prefix="tc08")
        create_event_ui(page, name="אירוע משימות", event_type="Party", attendees=60)
        page.click("#events-grid .event-card.ev-card")
        page.wait_for_selector("#top-subbar button[data-event-tab='tasks']", timeout=10000)
        page.click("#top-subbar button[data-event-tab='tasks']")
        page.wait_for_selector("#tasks-section:not(.hidden)", timeout=10000)

        page.click("#task-add-btn")
        page.fill("#task-title", "אישור תפריט קייטרינג")
        page.select_option("#task-priority", "high")
        page.click("#task-save-btn")
        page.wait_for_selector("#tasks-list:has-text('אישור תפריט קייטרינג')", timeout=10000)
        assert page.locator("#ts-total").inner_text().strip() == "1"

        page.locator("#tasks-list select").first.select_option("done")
        page.wait_for_function("document.getElementById('ts-pct').textContent.trim() === '100%'", timeout=10000)
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_08_task_management")

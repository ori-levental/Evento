"""E2E Test 04: Create an event and open its Event Overview screen."""

from playwright.sync_api import sync_playwright

from helpers import create_event_ui, register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        register_and_login_ui(page, prefix="tc04")
        create_event_ui(page, name="יום הולדת 50", event_type="Birthday", attendees=80)
        page.click("#events-grid button:has-text('צפה בפרטים')")
        page.wait_for_selector("#event-overview-view:not(.hidden)", timeout=10000)
        assert "יום הולדת 50" in page.locator("#overview-name").inner_text()
        assert "80" in page.locator("#overview-attendees").inner_text()
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_04_create_and_view_event")

"""E2E Test 09: Event Collaboration – add co-organizer and remove collaborator."""

from playwright.sync_api import sync_playwright

from helpers import create_event_ui, register_and_login_ui, unique_email


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        register_and_login_ui(page, prefix="tc09")
        create_event_ui(page, name="אירוע משותף", event_type="Family Gathering", attendees=40)

        page.click("#events-grid .event-card.ev-card")
        page.wait_for_selector("#top-subbar button[data-event-tab='collab']", timeout=10000)
        page.click("#top-subbar button[data-event-tab='collab']")
        page.wait_for_selector("#collab-section:not(.hidden)", timeout=10000)
        partner = unique_email("partner")
        page.fill("#collab-target-email", partner)
        page.select_option("#collab-role", "co_organizer")
        page.click("#add-collab-form button[type='submit']")
        page.wait_for_selector(f"#collaborators-list:has-text('{partner}')", timeout=10000)

        page.click("#collaborators-list button:has-text('הסר שותף')")
        page.wait_for_selector("#alert-box.success", timeout=10000)
        assert partner not in page.locator("#collaborators-list").inner_text()
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_09_event_collaboration")

"""E2E Test 10: AI Planning Assistant – off-topic Guardrail + live personalized recommendations."""

from playwright.sync_api import sync_playwright

from helpers import create_event_ui, register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        register_and_login_ui(page, prefix="tc10")
        create_event_ui(page, name="אירוע AI", event_type="Wedding", attendees=180)
        page.click("#events-grid .event-card.ev-card")
        page.wait_for_selector("#top-subbar button[data-event-tab='ai']", timeout=10000)
        page.click("#top-subbar button[data-event-tab='ai']")
        page.wait_for_selector("#ai-assistant-section:not(.hidden)", timeout=10000)

        # 1. Off-topic math must be blocked by Guardrail
        page.fill("#ai-chat-input", "כמה זה 20 כפול 20?")
        page.click("#ai-send-btn")
        page.wait_for_selector("#ai-chat-messages:has-text('Guardrail')", timeout=10000)

        # 2. Quick personalized recommendations button returns event-aware advice
        page.click("#ai-assistant-section button:has-text('ניתוח תקציב')")
        page.wait_for_selector("#ai-chat-messages:has-text('אירוע AI')", timeout=10000)
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_10_ai_assistant_and_guardrail")

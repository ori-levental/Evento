"""E2E Test 06: Vendor Management – add vendor, verify budget summary and payment balance."""

from playwright.sync_api import sync_playwright

from helpers import create_event_ui, register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        register_and_login_ui(page, prefix="tc06")
        create_event_ui(page, name="אירוע ספקים", event_type="Wedding", attendees=150)
        page.click("#events-grid button:has-text('צפה בפרטים')")
        page.wait_for_selector("#vendors-section", timeout=10000)

        page.click("#vendor-add-btn")
        page.fill("#vendor-name", "קייטרינג השף")
        page.select_option("#vendor-category", "Catering")
        page.fill("#vendor-phone", "050-1234567")
        page.fill("#vendor-price", "12000")
        page.fill("#vendor-deposit", "3000")
        page.select_option("#vendor-status", "deposit_paid")
        page.click("#vendor-save-btn")
        page.wait_for_selector("#vendors-list:has-text('קייטרינג השף')", timeout=10000)
        assert page.locator("#vs-count").inner_text().strip() == "1"
        assert page.locator("#vs-total").inner_text().strip() == "₪0"

        # Select the vendor to include its cost in the event budget
        page.check("#vendors-list .vendor-select-checkbox")
        page.wait_for_function("() => document.getElementById('vs-total').innerText.includes('12,000')", timeout=10000)
        assert "12,000" in page.locator("#vs-total").inner_text()
        assert "9,000" in page.locator("#vs-balance").inner_text()
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_06_vendor_management")

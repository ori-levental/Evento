"""E2E Test 03: Direct profile first/last name update without email verification code."""

from playwright.sync_api import sync_playwright

from helpers import register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        register_and_login_ui(page, prefix="tc03")
        page.click("#nav-btn-account")
        page.wait_for_selector("#profile-view:not(.hidden)", timeout=10000)
        page.fill("#profile-first-name", "David")
        page.fill("#profile-last-name", "Cohen")
        page.click("#name-update-form button[type='submit']")
        page.wait_for_selector("#alert-box.success", timeout=10000)
        assert "David Cohen" in page.locator("#nav-user-name").inner_text()
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_03_profile_name_update")

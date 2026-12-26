"""E2E Test 01: User registration with password policy and login to Events Dashboard."""

from playwright.sync_api import sync_playwright

from helpers import register_and_login_ui


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        email, _ = register_and_login_ui(page, prefix="tc01")
        assert page.locator("#top-navbar").is_visible()
        assert page.locator("#events-dashboard-view").is_visible()
        assert email in (page.locator("#profile-email").text_content() or "")
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_01_register_and_login")

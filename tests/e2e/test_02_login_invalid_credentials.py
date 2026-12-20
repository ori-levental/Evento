"""E2E Test 02: Login with invalid password displays error alert and blocks access."""

from playwright.sync_api import sync_playwright

from helpers import BASE_URL, strong_password, unique_email


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BASE_URL, wait_until="networkidle")
        page.fill("#login-email", unique_email("nonexistent"))
        page.fill("#login-password", strong_password())
        page.click("#login-form button[type='submit']")
        page.wait_for_selector("#alert-box.error", timeout=10000)
        assert page.locator("#auth-view").is_visible()
        browser.close()


if __name__ == "__main__":
    run()
    print("PASS: test_02_login_invalid_credentials")

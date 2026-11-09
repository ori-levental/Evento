"""
Unit tests for the standalone User Accounts module (Epic 1).
Tests registration validation (first_name, last_name, email, password),
one-way password encryption, login via email & password, and forgot-password email code recovery.
"""

import os
import sys
import unittest
from typing import List, Tuple

# Ensure the project root is in sys.path when running this test file directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.user_accounts import (
    AuthenticationError,
    DuplicateUserError,
    SQLiteUserRepository,
    UserAccountService,
    ValidationError,
    verify_secret,
)


class TestUserAccountsModule(unittest.TestCase):
    def setUp(self) -> None:
        self.sent_emails: List[Tuple[str, str, str]] = []

        def mock_email_sender(to_email: str, subject: str, body: str) -> None:
            self.sent_emails.append((to_email, subject, body))

        self.repo = SQLiteUserRepository(":memory:")
        self.service = UserAccountService(
            repository=self.repo,
            email_sender=mock_email_sender,
        )

    def test_successful_registration_and_one_way_encryption(self) -> None:
        user = self.service.register_user(
            first_name="Israel",
            last_name="Israeli",
            email="israel.israeli@example.com",
            password="StrongPassword1!",
            confirm_password="StrongPassword1!",
        )

        self.assertEqual(user.first_name, "Israel")
        self.assertEqual(user.last_name, "Israeli")
        self.assertEqual(user.email, "israel.israeli@example.com")

        # Verify password is encrypted with one-way hash (not stored in plain text)
        self.assertNotEqual(user.password_hash, "StrongPassword1!")
        self.assertEqual(len(user.password_hash), 64)  # SHA-256 hex digest length
        self.assertTrue(verify_secret("StrongPassword1!", user.password_hash, user.password_salt))

    def test_password_validation_rules(self) -> None:
        # 1. Passwords do not match
        with self.assertRaises(ValidationError):
            self.service.register_user(
                first_name="Israel",
                last_name="Israeli",
                email="israel.israeli@example.com",
                password="StrongPassword1!",
                confirm_password="DifferentPassword1!",
            )

        # 2. Shorter than 8 characters
        with self.assertRaises(ValidationError):
            self.service.register_user(
                first_name="Israel",
                last_name="Israeli",
                email="israel.israeli@example.com",
                password="Ab1!",
                confirm_password="Ab1!",
            )

        # 3. Missing uppercase letter
        with self.assertRaises(ValidationError):
            self.service.register_user(
                first_name="Israel",
                last_name="Israeli",
                email="israel.israeli@example.com",
                password="lowercase1!",
                confirm_password="lowercase1!",
            )

        # 4. Missing number
        with self.assertRaises(ValidationError):
            self.service.register_user(
                first_name="Israel",
                last_name="Israeli",
                email="israel.israeli@example.com",
                password="NoNumbersHere!",
                confirm_password="NoNumbersHere!",
            )

        # 5. Missing special character
        with self.assertRaises(ValidationError):
            self.service.register_user(
                first_name="Israel",
                last_name="Israeli",
                email="israel.israeli@example.com",
                password="NoSpecialChar123",
                confirm_password="NoSpecialChar123",
            )

    def test_login_with_email_and_password(self) -> None:
        self.service.register_user(
            first_name="Israel",
            last_name="Israeli",
            email="israel.israeli@example.com",
            password="StrongPassword1!",
            confirm_password="StrongPassword1!",
        )

        logged_in = self.service.login("israel.israeli@example.com", "StrongPassword1!")
        self.assertEqual(logged_in.email, "israel.israeli@example.com")
        self.assertEqual(logged_in.first_name, "Israel")
        self.assertEqual(logged_in.last_name, "Israeli")

        with self.assertRaises(AuthenticationError):
            self.service.login("israel.israeli@example.com", "WrongPassword1!")

    def test_forgot_password_email_code_recovery(self) -> None:
        self.service.register_user(
            first_name="Israel",
            last_name="Israeli",
            email="israel.israeli@example.com",
            password="OldPassword1!",
            confirm_password="OldPassword1!",
        )

        # Request reset code to email
        code = self.service.request_password_reset("israel.israeli@example.com")
        self.assertEqual(len(code), 6)
        self.assertTrue(code.isdigit())
        self.assertEqual(len(self.sent_emails), 1)
        self.assertIn(code, self.sent_emails[0][2])

        # Wrong code fails
        with self.assertRaises(AuthenticationError):
            self.service.reset_password_with_code(
                email="israel.israeli@example.com",
                code="000000" if code != "000000" else "999999",
                new_password="NewPassword2@",
                confirm_new_password="NewPassword2@",
            )

        # Valid code updates password
        self.service.reset_password_with_code(
            email="israel.israeli@example.com",
            code=code,
            new_password="NewPassword2@",
            confirm_new_password="NewPassword2@",
        )

        # Reusing the same code fails
        with self.assertRaises(AuthenticationError):
            self.service.reset_password_with_code(
                email="israel.israeli@example.com",
                code=code,
                new_password="AnotherPassword3#",
                confirm_new_password="AnotherPassword3#",
            )

        # Old password no longer works, new password works
        with self.assertRaises(AuthenticationError):
            self.service.login("israel.israeli@example.com", "OldPassword1!")

        logged_in = self.service.login("israel.israeli@example.com", "NewPassword2@")
        self.assertEqual(logged_in.email, "israel.israeli@example.com")

    def test_login_with_session_and_logout(self) -> None:
        self.service.register_user(
            first_name="Israel",
            last_name="Israeli",
            email="israel.israeli@example.com",
            password="StrongPassword1!",
            confirm_password="StrongPassword1!",
        )

        user, session = self.service.login_with_session(
            "israel.israeli@example.com", "StrongPassword1!"
        )
        self.assertTrue(session.is_valid())

        # Verify active session returns authenticated user
        authenticated_user = self.service.get_authenticated_user(session.session_token)
        self.assertEqual(authenticated_user.user_id, user.user_id)

        # Logout invalidates the session
        logged_out = self.service.logout(session.session_token)
        self.assertTrue(logged_out)

        with self.assertRaises(AuthenticationError):
            self.service.get_authenticated_user(session.session_token)


if __name__ == "__main__":
    unittest.main()

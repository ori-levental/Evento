"""
Unit tests for the Credential Change module:
- Updating first_name and last_name directly (no verification code required).
- Changing email or password via a two-step email verification code flow.
Uses Israel Israeli persona.
"""

import os
import sys
import unittest
from typing import List, Tuple

# Ensure the project root is in sys.path when running this test file directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from modules.user_accounts import (
    AuthenticationError,
    CredentialChangeService,
    SQLiteUserRepository,
    UserAccountService,
    ValidationError,
)


class TestCredentialChangeModule(unittest.TestCase):
    def setUp(self) -> None:
        self.sent_emails: List[Tuple[str, str, str]] = []

        def mock_email_sender(to_email: str, subject: str, body: str) -> None:
            self.sent_emails.append((to_email, subject, body))

        self.repo = SQLiteUserRepository(":memory:")
        self.account_service = UserAccountService(
            repository=self.repo,
            email_sender=mock_email_sender,
        )
        self.credential_service = CredentialChangeService(
            repository=self.repo,
            email_sender=mock_email_sender,
        )

        # Register Israel Israeli
        self.user = self.account_service.register_user(
            first_name="Israel",
            last_name="Israeli",
            email="israel.israeli@example.com",
            password="StrongPassword1!",
            confirm_password="StrongPassword1!",
        )

    def test_update_name_directly_without_email_code(self) -> None:
        updated_user = self.credential_service.update_name(
            user_id=self.user.user_id,
            first_name="Yisrael",
            last_name="Yisraeli",
        )
        self.assertEqual(updated_user.first_name, "Yisrael")
        self.assertEqual(updated_user.last_name, "Yisraeli")
        # Verify no email code was needed or sent
        self.assertEqual(len(self.sent_emails), 0)

        # Verify persisted in DB
        fetched = self.repo.get_by_id(self.user.user_id)
        self.assertEqual(fetched.first_name, "Yisrael")
        self.assertEqual(fetched.last_name, "Yisraeli")

    def test_change_password_two_step_verify_and_update(self) -> None:
        # Step 1: Request verification code to email
        code = self.credential_service.request_verification_code(self.user.user_id)
        self.assertEqual(len(self.sent_emails), 1)

        # Step 2: Verify code (before transitioning to clean password page)
        self.assertTrue(self.credential_service.verify_code(self.user.user_id, code))

        # Step 3: Weak password fails validation (and does NOT consume the valid code)
        with self.assertRaises(ValidationError):
            self.credential_service.change_password(
                user_id=self.user.user_id,
                code=code,
                new_password="weak",
                confirm_new_password="weak",
            )

        # Step 4: Valid strong password succeeds on the clean password step
        self.credential_service.change_password(
            user_id=self.user.user_id,
            code=code,
            new_password="NewStrongPassword2@",
            confirm_new_password="NewStrongPassword2@",
        )

        # Old password fails, new password works with email login
        with self.assertRaises(AuthenticationError):
            self.account_service.login("israel.israeli@example.com", "StrongPassword1!")

        logged_in = self.account_service.login("israel.israeli@example.com", "NewStrongPassword2@")
        self.assertEqual(logged_in.email, "israel.israeli@example.com")

    def test_change_email_two_step_verify_and_update(self) -> None:
        code = self.credential_service.request_verification_code(self.user.user_id)
        self.assertTrue(self.credential_service.verify_code(self.user.user_id, code))

        updated_user = self.credential_service.change_email(
            user_id=self.user.user_id,
            code=code,
            new_email="israel.updated@example.com",
        )
        self.assertEqual(updated_user.email, "israel.updated@example.com")

        # Login with the new email works
        logged_in = self.account_service.login("israel.updated@example.com", "StrongPassword1!")
        self.assertEqual(logged_in.user_id, self.user.user_id)

        # Reusing the same code fails
        with self.assertRaises(AuthenticationError):
            self.credential_service.change_email(
                user_id=self.user.user_id,
                code=code,
                new_email="israel.another@example.com",
            )


if __name__ == "__main__":
    unittest.main()

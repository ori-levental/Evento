"""
Module for updating user profile name (without code) and changing sensitive credentials
(password or email address) via a two-step email verification code flow:
1. Request verification code to email & verify the code.
2. Submit the new email or new password on a dedicated clean step.
Zero dependencies on other project modules.
"""

from datetime import datetime, timedelta
from typing import Optional

from .models import PasswordResetCode, User
from .repository import UserRepository
from .security import generate_reset_code, hash_secret, verify_secret
from .service import (
    AuthenticationError,
    DuplicateUserError,
    EmailSenderFunc,
    default_console_email_sender,
)
from .validators import EMAIL_REGEX, ValidationError, validate_password_strength


class CredentialChangeService:
    """
    Handles user profile & credential updates:
    - Updating first_name / last_name directly (no verification code required).
    - Changing email or password via a verified 6-digit email code.
    """

    def __init__(
        self,
        repository: Optional[UserRepository] = None,
        email_sender: Optional[EmailSenderFunc] = None,
        code_ttl_minutes: int = 15,
    ) -> None:
        self.repository = repository or UserRepository()
        self.email_sender = email_sender or default_console_email_sender
        self.code_ttl_minutes = code_ttl_minutes

    def update_name(
        self,
        user_id: str,
        first_name: str,
        last_name: str,
    ) -> User:
        """
        Updates the user's first_name and last_name directly without requiring an email code.
        """
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("משתמש לא נמצא במערכת.")

        errors = []
        if not first_name or not first_name.strip():
            errors.append("שם פרטי הוא שדה חובה.")
        if not last_name or not last_name.strip():
            errors.append("שם משפחה הוא שדה חובה.")

        if errors:
            raise ValidationError(errors)

        user.first_name = first_name.strip()
        user.last_name = last_name.strip()
        return self.repository.save_user(user)

    def request_verification_code(self, user_id: str) -> str:
        """
        Generates a 6-digit verification code and sends it to the user's registered email
        to authorize changing their password or email.
        """
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("משתמש לא נמצא במערכת.")

        plain_code = generate_reset_code()
        code_hash, code_salt = hash_secret(plain_code)
        expires_at = datetime.utcnow() + timedelta(minutes=self.code_ttl_minutes)

        verification_record = PasswordResetCode(
            email=user.email,
            code_hash=code_hash,
            code_salt=code_salt,
            expires_at=expires_at,
            used=False,
        )
        self.repository.save_reset_code(verification_record)

        subject = "Evento - קוד אישור לשינוי אימייל / סיסמה"
        body = (
            f"שלום {user.first_name} {user.last_name},\n"
            f"קוד האישור שלך לשינוי סיסמה / אימייל במערכת Evento הוא: {plain_code}\n"
            f"הקוד בתוקף ל-{self.code_ttl_minutes} דקות."
        )
        self.email_sender(user.email, subject, body)
        return plain_code

    def verify_code(self, user_id: str, code: str) -> bool:
        """
        Verifies that the 6-digit email code is valid, unexpired, and unused
        without consuming it yet (allows transitioning to the clean input page).
        """
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("משתמש לא נמצא במערכת.")

        self._check_code_record(user, code)
        return True

    def _check_code_record(self, user: User, code: str) -> PasswordResetCode:
        """
        Validates that the provided email code is valid, unexpired, and unused for the given user.
        """
        if not code or not code.strip():
            raise AuthenticationError("יש להזין קוד אישור שנשלח למייל.")

        record = self.repository.get_reset_code(user.email)
        if record is None:
            raise AuthenticationError("לא נמצאה בקשת אישור פעילה. יש לשלוח קוד למייל תחילה.")

        if record.used:
            raise AuthenticationError("קוד האישור כבר נוצל. יש לבקש קוד חדש למייל.")

        if record.is_expired():
            raise AuthenticationError("תוקף קוד האישור פג. יש לבקש קוד חדש למייל.")

        if not verify_secret(code.strip(), record.code_hash, record.code_salt):
            raise AuthenticationError("קוד האישור שהוזן שגוי.")

        return record

    def change_email(self, user_id: str, code: str, new_email: str) -> User:
        """
        Changes the user's email address after verifying the code sent to their email.
        """
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("משתמש לא נמצא במערכת.")

        record = self._check_code_record(user, code)

        if not new_email or not EMAIL_REGEX.match(new_email.strip().lower()):
            raise ValidationError(["כתובת האימייל החדשה אינה תקינה."])

        clean_email = new_email.strip().lower()
        existing_email_user = self.repository.get_by_email(clean_email)
        if existing_email_user is not None and existing_email_user.user_id != user.user_id:
            raise DuplicateUserError("כתובת האימייל החדשה כבר רשומה למשתמש אחר.")

        record.used = True
        self.repository.save_reset_code(record)

        user.email = clean_email
        return self.repository.save_user(user)

    def change_password(
        self,
        user_id: str,
        code: str,
        new_password: str,
        confirm_new_password: str,
    ) -> User:
        """
        Changes the user's password (with one-way encryption) after verifying the code sent to their email.
        """
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("משתמש לא נמצא במערכת.")

        record = self._check_code_record(user, code)

        errors = validate_password_strength(new_password or "", confirm_new_password or "")
        if errors:
            raise ValidationError(errors)

        new_hash, new_salt = hash_secret(new_password)
        user.password_hash = new_hash
        user.password_salt = new_salt

        record.used = True
        self.repository.save_reset_code(record)
        return self.repository.save_user(user)

    def delete_account(self, user_id: str, code: str) -> bool:
        """
        Deletes the user's account and invalidates all active sessions after verifying
        the confirmation code sent to their email.
        """
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("משתמש לא נמצא במערכת.")

        record = self._check_code_record(user, code)
        record.used = True
        self.repository.save_reset_code(record)
        return self.repository.delete_user(user_id)

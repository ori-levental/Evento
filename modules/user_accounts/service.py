"""
Business logic service for the User Accounts module (Epic 1).
Handles registration (first_name, last_name, email, password), one-way password encryption,
login via email & password, session management & logout, and 'Forgot Password' email code recovery.
"""

import uuid
from datetime import datetime, timedelta
from typing import Callable, Optional, Tuple

from .models import PasswordResetCode, User, UserSession
from .repository import UserRepository
from .security import generate_reset_code, generate_session_token, hash_secret, verify_secret
from .validators import ValidationError, validate_password_strength, validate_registration_data


class AuthenticationError(Exception):
    """Raised when login, session verification, or password reset verification fails."""


class DuplicateUserError(Exception):
    """Raised when an email address is already registered."""


# Type alias for pluggable email sender: (recipient_email, subject, body) -> None
EmailSenderFunc = Callable[[str, str, str], None]


def default_console_email_sender(recipient_email: str, subject: str, body: str) -> None:
    """Default email sender for development/testing without external SMTP setup."""
    print(f"[EMAIL -> {recipient_email}] Subject: {subject} | {body}")


class UserAccountService:
    """
    Standalone service for User Accounts (Epic 1).
    Completely decoupled from other Evento modules.
    """

    def __init__(
        self,
        repository: Optional[UserRepository] = None,
        email_sender: Optional[EmailSenderFunc] = None,
        reset_code_ttl_minutes: int = 15,
        session_ttl_hours: int = 24,
    ) -> None:
        self.repository = repository or UserRepository()
        self.email_sender = email_sender or default_console_email_sender
        self.reset_code_ttl_minutes = reset_code_ttl_minutes
        self.session_ttl_hours = session_ttl_hours

    def register_user(
        self,
        first_name: str,
        last_name: str,
        email: str,
        password: str,
        confirm_password: str,
    ) -> User:
        """
        Registers a new user after validating all required fields and password rules,
        checking email uniqueness, and applying one-way salted hashing to the password.
        """
        validate_registration_data(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=password,
            confirm_password=confirm_password,
        )

        clean_email = email.strip().lower()

        if self.repository.get_by_email(clean_email) is not None:
            raise DuplicateUserError("כתובת האימייל כבר רשומה במערכת.")

        password_hash, password_salt = hash_secret(password)

        user = User(
            user_id=str(uuid.uuid4()),
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            email=clean_email,
            password_hash=password_hash,
            password_salt=password_salt,
        )
        return self.repository.save_user(user)

    def login(self, email: str, password: str) -> User:
        """
        Authenticates a user by email and password using one-way hash verification.
        """
        if not email or not password:
            raise AuthenticationError("יש להזין אימייל וסיסמה.")
        if len(password) > 128:
            raise AuthenticationError("אימייל או סיסמה שגויים.")

        user = self.repository.get_by_email(email.strip().lower())

        if user is None or not verify_secret(password, user.password_hash, user.password_salt):
            raise AuthenticationError("אימייל או סיסמה שגויים.")

        return user

    def login_with_session(self, email: str, password: str) -> Tuple[User, UserSession]:
        """
        Authenticates a user by email and password and creates an active UserSession token.
        """
        user = self.login(email, password)
        session = UserSession(
            session_token=generate_session_token(),
            user_id=user.user_id,
            expires_at=datetime.utcnow() + timedelta(hours=self.session_ttl_hours),
            is_active=True,
        )
        self.repository.save_session(session)
        return user, session

    def get_authenticated_user(self, session_token: str) -> User:
        """
        Verifies an active session token and returns the authenticated User.
        Raises AuthenticationError if the token is missing, logged out, or expired.
        """
        if not session_token or not session_token.strip():
            raise AuthenticationError("לא סופק טוקן התחברות (Session Token).")

        session = self.repository.get_session(session_token.strip())
        if session is None or not session.is_valid():
            raise AuthenticationError("החיבור אינו תקף או שפג תוקפו. יש להתחבר מחדש.")

        user = self.repository.get_by_id(session.user_id)
        if user is None:
            raise AuthenticationError("המשתמש המשויך לחיבור זה אינו קיים.")

        return user

    def logout(self, session_token: str) -> bool:
        """
        Logs out the user by invalidating the given session token.
        """
        if not session_token or not session_token.strip():
            raise AuthenticationError("לא סופק טוקן התחברות להתנתקות.")

        session = self.repository.get_session(session_token.strip())
        if session is None or not session.is_active:
            return False

        session.is_active = False
        self.repository.save_session(session)
        return True

    def request_password_reset(self, email: str) -> str:
        """
        Initiates 'Forgot Password' flow:
        Generates a 6-digit recovery code, stores its one-way hash with expiration,
        and sends the plain code to the user's email.
        Returns the generated code (useful for testing/dev inspection).
        """
        if not email or not email.strip():
            raise ValidationError(["יש להזין כתובת אימייל."])

        user = self.repository.get_by_email(email.strip().lower())
        if user is None:
            raise AuthenticationError("לא נמצא משתמש הרשום עם כתובת האימייל הזו.")

        plain_code = generate_reset_code()
        code_hash, code_salt = hash_secret(plain_code)
        expires_at = datetime.utcnow() + timedelta(minutes=self.reset_code_ttl_minutes)

        reset_record = PasswordResetCode(
            email=user.email,
            code_hash=code_hash,
            code_salt=code_salt,
            expires_at=expires_at,
            used=False,
        )
        self.repository.save_reset_code(reset_record)

        subject = "Evento - קוד איפוס סיסמה"
        body = (
            f"שלום {user.first_name} {user.last_name},\n"
            f"קוד האימות שלך לאיפוס הסיסמה במערכת Evento הוא: {plain_code}\n"
            f"הקוד בתוקף ל-{self.reset_code_ttl_minutes} דקות."
        )
        self.email_sender(user.email, subject, body)
        return plain_code

    def reset_password_with_code(
        self,
        email: str,
        code: str,
        new_password: str,
        confirm_new_password: str,
    ) -> User:
        """
        Completes the 'Forgot Password' flow by verifying the email recovery code,
        enforcing password complexity on the new password, updating the user's one-way hash,
        and invalidating any previous sessions.
        """
        if not email or not code:
            raise AuthenticationError("יש להזין אימייל וקוד אימות.")

        clean_email = email.strip().lower()
        user = self.repository.get_by_email(clean_email)
        reset_record = self.repository.get_reset_code(clean_email)

        if user is None or reset_record is None:
            raise AuthenticationError("בקשת איפוס סיסמה לא קיימת עבור אימייל זה.")

        if reset_record.used:
            raise AuthenticationError("קוד האימות כבר נוצל. יש לבקש קוד חדש.")

        if reset_record.is_expired():
            raise AuthenticationError("תוקף קוד האימות פג. יש לבקש קוד חדש.")

        if not verify_secret(code.strip(), reset_record.code_hash, reset_record.code_salt):
            raise AuthenticationError("קוד האימות שגוי.")

        password_errors = validate_password_strength(new_password, confirm_new_password)
        if password_errors:
            raise ValidationError(password_errors)

        new_hash, new_salt = hash_secret(new_password)
        user.password_hash = new_hash
        user.password_salt = new_salt
        self.repository.save_user(user)

        reset_record.used = True
        self.repository.save_reset_code(reset_record)
        self.repository.invalidate_user_sessions(user.user_id)

        return user

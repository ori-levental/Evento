"""
Standalone User Accounts package (Epic 1).
Zero dependencies on other project modules.
"""

from .credential_change import CredentialChangeService
from .models import PasswordResetCode, User, UserSession
from .repository import SQLiteUserRepository, UserRepository
from .security import generate_reset_code, generate_session_token, hash_secret, verify_secret
from .service import AuthenticationError, DuplicateUserError, UserAccountService
from .validators import ValidationError, validate_password_strength, validate_registration_data

__all__ = [
    "User",
    "PasswordResetCode",
    "UserSession",
    "UserRepository",
    "SQLiteUserRepository",
    "hash_secret",
    "verify_secret",
    "generate_reset_code",
    "generate_session_token",
    "UserAccountService",
    "CredentialChangeService",
    "AuthenticationError",
    "DuplicateUserError",
    "ValidationError",
    "validate_password_strength",
    "validate_registration_data",
]

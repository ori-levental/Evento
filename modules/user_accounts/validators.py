"""
Input validation rules for the User Accounts module (Epic 1).
Enforces registration fields (first_name, last_name, email) and password policy:
- At least 8 characters
- At least 1 uppercase letter
- At least 1 digit
- At least 1 special character
- Password confirmation match
"""

import re
from typing import List


class ValidationError(ValueError):
    """Raised when user input fails validation rules."""

    def __init__(self, errors: List[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
MAX_PASSWORD_LENGTH = 128
MAX_NAME_LENGTH = 80
MAX_EMAIL_LENGTH = 254


def validate_password_strength(password: str, confirm_password: str) -> List[str]:
    """
    Validates password complexity and confirmation match.
    Returns a list of error messages (empty list if valid).
    """
    errors: List[str] = []

    if password != confirm_password:
        errors.append("הסיסמאות אינן תואמות (password and confirm_password must match).")

    if len(password) < 8:
        errors.append("הסיסמה חייבת להכיל לפחות 8 תווים.")
    elif len(password) > MAX_PASSWORD_LENGTH:
        errors.append(f"הסיסמה יכולה להכיל עד {MAX_PASSWORD_LENGTH} תווים.")

    if not re.search(r"[A-Z]", password):
        errors.append("הסיסמה חייבת להכיל לפחות אות גדולה אחת באנגלית (A-Z).")

    if not re.search(r"[0-9]", password):
        errors.append("הסיסמה חייבת להכיל לפחות מספר אחד (0-9).")

    if not re.search(r"[^A-Za-z0-9\s]", password):
        errors.append("הסיסמה חייבת להכיל לפחות תו מיוחד אחד (כגון !@#$%^&*).")

    return errors


def validate_registration_data(
    first_name: str,
    last_name: str,
    email: str,
    password: str,
    confirm_password: str,
) -> None:
    """
    Validates all registration fields (first_name, last_name, email, password, confirm_password).
    Raises ValidationError with all collected issues if any rule fails.
    """
    errors: List[str] = []

    if not first_name or not first_name.strip():
        errors.append("שם פרטי הוא שדה חובה.")
    elif len(first_name.strip()) > MAX_NAME_LENGTH:
        errors.append(f"שם פרטי יכול להכיל עד {MAX_NAME_LENGTH} תווים.")

    if not last_name or not last_name.strip():
        errors.append("שם משפחה הוא שדה חובה.")
    elif len(last_name.strip()) > MAX_NAME_LENGTH:
        errors.append(f"שם משפחה יכול להכיל עד {MAX_NAME_LENGTH} תווים.")

    if not email or len(email.strip()) > MAX_EMAIL_LENGTH or not EMAIL_REGEX.match(email.strip()):
        errors.append("כתובת האימייל אינה תקינה.")

    errors.extend(validate_password_strength(password, confirm_password))

    if errors:
        raise ValidationError(errors)

"""
Cryptographic security utilities for the User Accounts module (Epic 1).
Implements one-way salted hashing (PBKDF2-HMAC-SHA256), secure reset code generation,
and cryptographic session token generation.
"""

import hashlib
import hmac
import secrets
from typing import Optional, Tuple

HASH_ITERATIONS = 100_000


def hash_secret(plain_text: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """
    Hashes a password or secret using one-way PBKDF2-HMAC-SHA256.
    Returns (digest_hex, salt_hex).
    """
    if salt is None:
        salt = secrets.token_hex(16)

    derived_key = hashlib.pbkdf2_hmac(
        "sha256",
        plain_text.encode("utf-8"),
        salt.encode("utf-8"),
        HASH_ITERATIONS,
    )
    return derived_key.hex(), salt


def verify_secret(plain_text: str, expected_hash: str, salt: str) -> bool:
    """
    Verifies a plain-text password/code against a stored one-way hash and salt
    using constant-time comparison.
    """
    computed_hash, _ = hash_secret(plain_text, salt=salt)
    return hmac.compare_digest(computed_hash, expected_hash)


def generate_reset_code() -> str:
    """
    Generates a cryptographically secure 6-digit numeric reset code for email recovery.
    """
    return f"{secrets.randbelow(900000) + 100000}"


def generate_session_token() -> str:
    """
    Generates a cryptographically secure random session token for authenticated users.
    """
    return secrets.token_urlsafe(32)

"""
Password hashing for the advocate portal.

hashlib.pbkdf2_hmac from the standard library, so no new dependency. Format
is "pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>", which is self
describing and lets the iteration count be raised later without invalidating
existing hashes.
"""
import hashlib
import hmac
import os

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 240_000


def hash_password(password: str, *, iterations: int = ITERATIONS) -> str:
    if not password:
        raise ValueError("refusing to hash an empty password")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Constant-time check. False for an empty password or a malformed hash."""
    if not password or not stored:
        return False
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$", 3)
        if algorithm != ALGORITHM:
            return False
        expected = bytes.fromhex(digest_hex)
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, expected)


def public_advocate(advocate: dict) -> dict:
    """An advocate record with every credential field removed.

    GET /api/advocates returned a registered advocate's password verbatim, so
    anything that leaves the API goes through here.
    """
    if not isinstance(advocate, dict):
        return advocate
    return {k: v for k, v in advocate.items() if k not in {"password", "password_hash"}}

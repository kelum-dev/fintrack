"""FinTrack's password rules, and storing passwords as Argon2id hashes that can't be turned back."""

from functools import lru_cache
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

MIN_LENGTH = 12
MAX_LENGTH = 128
# Shorter email names would rule out too many passwords by chance.
MIN_EMAIL_NAME_LENGTH = 4

COMMON_PASSWORDS_FILE = Path(__file__).with_name("common_passwords.txt")

# argon2-cffi's defaults follow RFC 9106: Argon2id with 64 MiB of memory and 3 passes.
hasher = PasswordHasher()


@lru_cache
def common_passwords() -> frozenset[str]:
    lines = COMMON_PASSWORDS_FILE.read_text(encoding="utf-8").splitlines()
    return frozenset(line.lower() for line in lines if line and not line.startswith("# "))


# Checked against when the email is unknown, so a failed login always takes the time of one hash
# check, and a stopwatch can't tell who has signed up. Made at startup, not during a login.
STAND_IN_HASH = hasher.hash("a password that belongs to nobody")


def password_problem(password: str, email: str) -> str | None:
    """Say what is wrong with a new password, for the person choosing it, or None if nothing."""
    if len(password) < MIN_LENGTH:
        return f"Use at least {MIN_LENGTH} characters."
    if len(password) > MAX_LENGTH:
        return f"Use at most {MAX_LENGTH} characters."
    if password.lower() in common_passwords():
        return "This password is too common."
    email_name = email.rpartition("@")[0].lower()
    if len(email_name) >= MIN_EMAIL_NAME_LENGTH and email_name in password.lower():
        return "The password can't contain the part of your email before @."
    return None


def hash_password(password: str) -> str:
    """Hash with a new random salt, which is stored inside the result."""
    return hasher.hash(password)


def check_login(password: str, password_hash: str | None) -> bool:
    """Whether the password matches. Without a stored hash it does the same work, then fails."""
    if password_hash is None:
        matches(STAND_IN_HASH, password)
        return False
    return matches(password_hash, password)


def matches(password_hash: str, password: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False

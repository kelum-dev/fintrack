"""FinTrack's rules for signing up and logging in. Knows nothing about HTTP or SQL."""

from sqlalchemy.orm import Session

from app.auth.passwords import check_login, hash_password, password_problem
from app.users.models import User
from app.users.repository import add_user, find_user_by_email


class SignUpClosed(Exception):
    """Sign-up is turned off by a setting."""


class PasswordRejected(Exception):
    """The new password breaks a rule. The message says which, for the person choosing it."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class LoginFailed(Exception):
    """The email or the password is wrong. Which one is never said."""


def sign_up(
    session: Session, *, email: str, password: str, base_currency: str, sign_up_enabled: bool
) -> User:
    """Create a User. Raises SignUpClosed, PasswordRejected, or EmailTaken from the repository."""
    if not sign_up_enabled:
        raise SignUpClosed
    problem = password_problem(password, email)
    if problem is not None:
        raise PasswordRejected(problem)
    return add_user(session, email, hash_password(password), base_currency)


def log_in(session: Session, *, email: str, password: str) -> User:
    """Find the User with this email and password, or raise LoginFailed."""
    user = find_user_by_email(session, email)
    # One hash check either way, so an unknown email takes as long as a wrong password.
    if not check_login(password, user.password_hash if user else None) or user is None:
        raise LoginFailed
    return user

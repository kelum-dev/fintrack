"""Storing and finding Users. The only code that knows about the users table's queries."""

from psycopg import errors
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.users.models import User

EMAIL_INDEX = "uq_users_email_lower"


class EmailTaken(Exception):
    """Another User already has this email, ignoring upper and lower case."""


def add_user(session: Session, email: str, password_hash: str, base_currency: str) -> User:
    user = User(email=email, password_hash=password_hash, base_currency=base_currency)
    session.add(user)
    try:
        # Saving now lets the database's unique index decide, even when two people sign up with
        # the same email at the same moment. Checking first would leave a gap between the two.
        session.flush()
    except IntegrityError as error:
        if isinstance(error.orig, errors.UniqueViolation) and (
            error.orig.diag.constraint_name == EMAIL_INDEX
        ):
            raise EmailTaken from None
        raise
    return user


def find_user_by_email(session: Session, email: str) -> User | None:
    # PostgreSQL text can't hold a null character, so no User has such an email, and asking would
    # be an error. Answering "nobody" lets the login fail like any other.
    if "\0" in email:
        return None
    # lower() on both sides matches the unique index, so the search uses it.
    return session.scalar(select(User).where(func.lower(User.email) == func.lower(email)))


def get_user(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def lock_user(session: Session, user_id: int) -> User | None:
    """Lock the User's row until this request's changes are saved or undone.

    Changing the base currency takes this lock, and adding an Account takes a shared one
    (lock_user_for_new_account), so the two can't overlap. Without them, both could check "no
    Accounts yet" at the same moment and both succeed. Changes to Categories take it too, so
    that one User's happen one after the other.
    """
    return session.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def lock_user_for_new_account(session: Session, user_id: int) -> None:
    """A shared lock: it waits for a base currency change, but two new Accounts don't wait for
    each other."""
    session.execute(select(User.id).where(User.id == user_id).with_for_update(read=True))

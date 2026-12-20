"""FinTrack's rules for Users. Knows nothing about HTTP or SQL."""

from sqlalchemy.orm import Session

from app.accounts.repository import user_has_accounts
from app.users.models import User
from app.users.repository import lock_user


class BaseCurrencyLocked(Exception):
    """The User has an Account, whose opening balance is already an amount in this currency."""


def change_base_currency(session: Session, user_id: int, base_currency: str) -> User:
    # The lock makes a first Account being added at the same moment wait, or makes this wait
    # for it, so the check below can't miss it.
    user = lock_user(session, user_id)
    assert user is not None, "the User was found when the request started"
    if user_has_accounts(session, user_id):
        raise BaseCurrencyLocked
    user.base_currency = base_currency
    session.flush()
    return user

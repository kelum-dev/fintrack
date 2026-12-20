"""FinTrack's rules for Transactions. Knows nothing about HTTP or SQL."""

import datetime as dt
from typing import Any

from sqlalchemy.orm import Session

from app.accounts.repository import find_account_for_new_transaction
from app.accounts.service import AccountNotFound
from app.categories.repository import find_category_for_transaction
from app.categories.service import CategoryNotFound
from app.transactions import repository
from app.transactions.models import Transaction

# The time zone furthest ahead, where each new date starts first.
FURTHEST_AHEAD = dt.timezone(dt.timedelta(hours=14))


class TransactionNotFound(Exception):
    """No Transaction with this id belongs to the User. It may belong to someone else."""


class AccountArchived(Exception):
    """An archived Account takes no new Transactions."""


class FutureDate(Exception):
    """The date hasn't started yet in any time zone."""


def add_transaction(session: Session, user_id: int, details: dict[str, Any]) -> Transaction:
    """The details are the columns of a Transaction, such as account_id, date and amount.

    Raises FutureDate, AccountNotFound, AccountArchived or CategoryNotFound.
    """
    check_details(session, user_id, details)
    return repository.add_transaction(session, details)


def get_transaction(session: Session, user_id: int, transaction_id: int) -> Transaction:
    transaction = repository.find_transaction(session, user_id, transaction_id)
    if transaction is None:
        raise TransactionNotFound
    return transaction


def change_transaction(
    session: Session, user_id: int, transaction_id: int, changes: dict[str, Any]
) -> Transaction:
    """Change the given details, under the same rules as a new Transaction's.

    A Transaction that is already in an archived Account can still be corrected, but none can be
    moved into one.
    """
    transaction = get_transaction(session, user_id, transaction_id)
    changes = {
        field: value for field, value in changes.items() if value != getattr(transaction, field)
    }
    check_details(session, user_id, changes)
    for field, value in changes.items():
        setattr(transaction, field, value)
    session.flush()
    return transaction


def delete_transaction(session: Session, user_id: int, transaction_id: int) -> None:
    repository.delete_transaction(session, get_transaction(session, user_id, transaction_id))


def latest_date(now: dt.datetime) -> dt.date:
    """Today in the time zone furthest ahead, so that nobody is refused their own "today"."""
    return now.astimezone(FURTHEST_AHEAD).date()


def check_details(session: Session, user_id: int, details: dict[str, Any]) -> None:
    """Check the details that depend on more than their own form. Ones left out are fine."""
    if "date" in details and details["date"] > latest_date(dt.datetime.now(dt.UTC)):
        raise FutureDate
    if "account_id" in details:
        account = find_account_for_new_transaction(session, user_id, details["account_id"])
        if account is None:
            raise AccountNotFound
        if account.archived:
            raise AccountArchived
    if details.get("category_id") is not None and (
        find_category_for_transaction(session, user_id, details["category_id"]) is None
    ):
        raise CategoryNotFound

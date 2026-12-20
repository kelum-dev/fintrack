"""FinTrack's rules for Transactions. Knows nothing about HTTP or SQL."""

import datetime as dt
from collections.abc import Sequence
from typing import Any

from sqlalchemy.orm import Session

from app.accounts.repository import find_account_for_new_transaction
from app.accounts.service import AccountNotFound, get_account
from app.categories.repository import find_category, find_category_for_transaction
from app.categories.service import CategoryNotFound
from app.transactions import repository
from app.transactions.models import Transaction
from app.transactions.repository import TransactionFilters

# The time zone furthest ahead, where each new date starts first.
FURTHEST_AHEAD = dt.timezone(dt.timedelta(hours=14))


class TransactionNotFound(Exception):
    """No Transaction with this id belongs to the User. It may belong to someone else."""


class AccountArchived(Exception):
    """An archived Account takes no new Transactions."""


class FutureDate(Exception):
    """The date hasn't started yet in any time zone."""


class PartOfTransfer(Exception):
    """Changing one Transaction of a Transfer alone would create or lose money."""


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


def list_transactions(
    session: Session, user_id: int, filters: TransactionFilters, *, page: int, page_size: int
) -> tuple[Sequence[Transaction], int]:
    """One page of the User's Transactions that match every filter, newest first, and how many
    match on all pages.

    Raises AccountNotFound or CategoryNotFound if a filter names one the User can't see. An empty
    list would say that it exists but has no Transactions.
    """
    if filters.account_id is not None:
        get_account(session, user_id, filters.account_id)
    if filters.category_id is not None and (
        find_category(session, user_id, filters.category_id) is None
    ):
        raise CategoryNotFound
    return repository.list_transactions(session, user_id, filters, page=page, page_size=page_size)


def change_transaction(
    session: Session, user_id: int, transaction_id: int, changes: dict[str, Any]
) -> Transaction:
    """Change the given details, under the same rules as a new Transaction's.

    A Transaction that is already in an archived Account can still be corrected, but none can be
    moved into one.
    """
    transaction = get_separate(session, user_id, transaction_id)
    changes = {
        field: value for field, value in changes.items() if value != getattr(transaction, field)
    }
    check_details(session, user_id, changes)
    for field, value in changes.items():
        setattr(transaction, field, value)
    session.flush()
    return transaction


def delete_transaction(session: Session, user_id: int, transaction_id: int) -> None:
    repository.delete_transaction(session, get_separate(session, user_id, transaction_id))


def latest_date(now: dt.datetime) -> dt.date:
    """Today in the time zone furthest ahead, so that nobody is refused their own "today"."""
    return now.astimezone(FURTHEST_AHEAD).date()


def check_details(session: Session, user_id: int, details: dict[str, Any]) -> None:
    """Check the details that depend on more than their own form. Ones left out are fine."""
    if "date" in details:
        check_date(details["date"])
    if "account_id" in details:
        check_account(session, user_id, details["account_id"])
    if details.get("category_id") is not None and (
        find_category_for_transaction(session, user_id, details["category_id"]) is None
    ):
        raise CategoryNotFound


def check_date(date: dt.date) -> None:
    if date > latest_date(dt.datetime.now(dt.UTC)):
        raise FutureDate


def check_account(session: Session, user_id: int, account_id: int) -> None:
    """Check that the Account can take a new Transaction, and keep it that way until this
    request's changes are saved."""
    account = find_account_for_new_transaction(session, user_id, account_id)
    if account is None:
        raise AccountNotFound
    if account.archived:
        raise AccountArchived


def get_separate(session: Session, user_id: int, transaction_id: int) -> Transaction:
    """A Transaction that can be changed by itself, so not one of a Transfer's two."""
    transaction = get_transaction(session, user_id, transaction_id)
    if transaction.transfer_id is not None:
        raise PartOfTransfer
    return transaction

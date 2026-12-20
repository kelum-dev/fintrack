"""A Transaction being added while its Account or Category is archived or deleted. These need real,
separate database connections that commit, so they don't use the usual test sessions."""

import datetime as dt
import threading
from collections.abc import Callable
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.accounts.repository import AccountHasTransactions
from app.categories import service as categories
from app.database import get_session_factory
from app.transactions import service as transactions

Action = Callable[[Session], object]


@pytest.fixture
def account_id(committed_user: int) -> int:
    with get_session_factory().begin() as session:
        return accounts.add_account(
            session, committed_user, name="Everyday", type="checking", opening_balance=Decimal(0)
        ).id


@pytest.fixture
def category_id(committed_user: int) -> int:
    with get_session_factory().begin() as session:
        return categories.add_category(
            session, committed_user, name="Hobbies", kind="spending", parent_id=None
        ).id


def add(user_id: int, account_id: int, category_id: int | None = None) -> Action:
    details = {
        "account_id": account_id,
        "date": dt.date(2026, 11, 3),
        "amount": Decimal("-4.00"),
        "description": "Coffee",
        "category_id": category_id,
    }
    return lambda session: transactions.add_transaction(session, user_id, details)


def second_outcome(first: Action, second: Action) -> str:
    """Start `second` while `first` is done but not yet saved. Return "done", or the name of the
    rule that refused it."""
    outcome: list[str] = []

    def run() -> None:
        try:
            with get_session_factory().begin() as session:
                second(session)
            outcome.append("done")
        except Exception as error:
            outcome.append(type(error).__name__)

    with get_session_factory().begin() as session:
        first(session)
        thread = threading.Thread(target=run)
        thread.start()
        thread.join(timeout=1)
        waited = thread.is_alive()
    thread.join(timeout=10)
    assert waited, "the second request didn't wait for the first"
    [result] = outcome
    return result


def test_adding_waits_for_the_account_being_archived(committed_user: int, account_id: int) -> None:
    def archive(session: Session) -> None:
        accounts.change_account(session, committed_user, account_id, {"archived": True})

    outcome = second_outcome(archive, add(committed_user, account_id))

    assert outcome == transactions.AccountArchived.__name__


def test_adding_waits_for_the_account_being_deleted(committed_user: int, account_id: int) -> None:
    def delete(session: Session) -> None:
        accounts.delete_account(session, committed_user, account_id)

    outcome = second_outcome(delete, add(committed_user, account_id))

    assert outcome == accounts.AccountNotFound.__name__


def test_deleting_an_account_waits_for_a_transaction_being_added(
    committed_user: int, account_id: int
) -> None:
    def delete(session: Session) -> None:
        accounts.delete_account(session, committed_user, account_id)

    outcome = second_outcome(add(committed_user, account_id), delete)

    assert outcome == AccountHasTransactions.__name__


def test_adding_waits_for_the_category_being_deleted(
    committed_user: int, account_id: int, category_id: int
) -> None:
    def delete(session: Session) -> None:
        categories.delete_category(session, committed_user, category_id)

    outcome = second_outcome(delete, add(committed_user, account_id, category_id))

    assert outcome == categories.CategoryNotFound.__name__

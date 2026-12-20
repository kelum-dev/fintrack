"""Rules the transactions table enforces itself, whatever code writes to it."""

import datetime as dt
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.categories.models import Category
from app.transactions.models import Transaction
from app.transfers.models import Transfer
from app.users.models import User


@pytest.fixture
def account_id(session: Session) -> int:
    user = User(email="ada@example.com", password_hash="not-a-real-hash", base_currency="AUD")
    session.add(user)
    session.flush()
    account = Account(
        user_id=user.id, name="Everyday", type="checking", opening_balance=Decimal("0")
    )
    session.add(account)
    session.flush()
    return account.id


def make_transaction(account: int, **changes: object) -> Transaction:
    values: dict[str, object] = {
        "account_id": account,
        "date": dt.date(2026, 11, 3),
        "amount": Decimal("-4.00"),
        "description": "Coffee",
    }
    return Transaction(**(values | changes))


@pytest.mark.parametrize(
    ("changes", "rule"),
    [
        ({"amount": Decimal("0")}, "ck_transactions_amount_not_zero"),
        ({"description": ""}, "ck_transactions_description_length"),
        ({"account_id": 999_999_999}, "fk_transactions_account_id"),
        ({"category_id": 999_999_999}, "fk_transactions_category_id"),
    ],
)
def test_a_transaction_that_breaks_a_rule_cannot_be_stored(
    session: Session, account_id: int, changes: dict[str, object], rule: str
) -> None:
    session.add(make_transaction(account_id, **changes))

    with pytest.raises(IntegrityError, match=rule):
        session.flush()


def test_a_transfer_cannot_have_two_transactions_with_money_out(
    session: Session, account_id: int
) -> None:
    transfer = Transfer()
    session.add(transfer)
    session.flush()
    session.add(make_transaction(account_id, transfer_id=transfer.id))
    session.flush()
    session.add(make_transaction(account_id, transfer_id=transfer.id))

    with pytest.raises(IntegrityError, match="uq_transactions_transfer_id_money_in"):
        session.flush()


def test_a_transaction_of_a_transfer_cannot_have_a_category(
    session: Session, account_id: int
) -> None:
    transfer = Transfer()
    session.add(transfer)
    session.flush()
    food = session.scalars(select(Category.id).where(Category.name == "Food")).one()
    session.add(make_transaction(account_id, transfer_id=transfer.id, category_id=food))

    with pytest.raises(IntegrityError, match="ck_transactions_transfer_without_category"):
        session.flush()

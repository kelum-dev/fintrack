"""Rules the transactions table enforces itself, whatever code writes to it."""

import datetime as dt
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.transactions.models import Transaction
from app.users.models import User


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
    session: Session, changes: dict[str, object], rule: str
) -> None:
    user = User(email="ada@example.com", password_hash="not-a-real-hash", base_currency="AUD")
    session.add(user)
    session.flush()
    account = Account(
        user_id=user.id, name="Everyday", type="checking", opening_balance=Decimal("0")
    )
    session.add(account)
    session.flush()
    values: dict[str, object] = {
        "account_id": account.id,
        "date": dt.date(2026, 11, 3),
        "amount": Decimal("-4.00"),
        "description": "Coffee",
    }
    session.add(Transaction(**(values | changes)))

    with pytest.raises(IntegrityError, match=rule):
        session.flush()

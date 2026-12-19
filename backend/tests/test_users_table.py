from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.users.models import User


def make_user(**changes: str | None) -> User:
    values = {"email": "ada@example.com", "password_hash": "not-a-real-hash"}
    return User(**(values | {"base_currency": "USD"} | changes))


def test_the_database_fills_in_the_id_and_creation_time(session: Session) -> None:
    user = make_user()
    session.add(user)
    session.commit()

    assert user.id > 0
    assert user.created_at.tzinfo is not None
    assert abs(datetime.now(UTC) - user.created_at) < timedelta(minutes=1)


def test_emails_that_differ_only_in_case_cannot_both_be_stored(session: Session) -> None:
    session.add(make_user(email="ada@example.com"))
    session.commit()
    session.add(make_user(email="Ada@Example.COM"))

    with pytest.raises(IntegrityError, match="uq_users_email_lower"):
        session.commit()


@pytest.mark.parametrize("currency", ["usd", "US", "USDT", "U5D", "", "USD\n"])
def test_base_currency_must_be_three_capital_letters(session: Session, currency: str) -> None:
    session.add(make_user(base_currency=currency))

    with pytest.raises(IntegrityError, match="ck_users_base_currency_format"):
        session.commit()


@pytest.mark.parametrize("column", ["email", "password_hash", "base_currency"])
def test_required_columns_cannot_be_empty(session: Session, column: str) -> None:
    session.add(make_user(**{column: None}))

    with pytest.raises(IntegrityError, match=f'null value in column "{column}"'):
        session.commit()

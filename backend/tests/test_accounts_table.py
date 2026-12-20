"""Rules the accounts table enforces itself, whatever code writes to it."""

from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.users.models import User


def add_user(session: Session, email: str) -> int:
    user = User(email=email, password_hash="not-a-real-hash", base_currency="AUD")
    session.add(user)
    session.flush()
    return user.id


def make_account(user_id: int, **changes: object) -> Account:
    values: dict[str, object] = {
        "user_id": user_id,
        "name": "Everyday",
        "type": "checking",
        "opening_balance": Decimal("0"),
    }
    return Account(**(values | changes))


def test_names_that_differ_only_in_case_cannot_both_belong_to_one_user(session: Session) -> None:
    ada = add_user(session, "ada@example.com")
    session.add(make_account(ada, name="Everyday"))
    session.flush()
    session.add(make_account(ada, name="EVERYDAY"))

    with pytest.raises(IntegrityError, match="uq_accounts_user_id_name_lower"):
        session.flush()


def test_two_users_can_use_the_same_name(session: Session) -> None:
    session.add(make_account(add_user(session, "ada@example.com")))
    session.add(make_account(add_user(session, "ben@example.com")))

    session.flush()


def test_an_unknown_type_cannot_be_stored(session: Session) -> None:
    session.add(make_account(add_user(session, "ada@example.com"), type="investment"))

    with pytest.raises(IntegrityError, match="ck_accounts_type"):
        session.flush()


def test_an_account_must_belong_to_an_existing_user(session: Session) -> None:
    session.add(make_account(999_999))

    with pytest.raises(IntegrityError, match="fk_accounts_user_id"):
        session.flush()


def test_a_new_account_is_not_archived(session: Session) -> None:
    account = make_account(add_user(session, "ada@example.com"))
    session.add(account)
    session.flush()
    session.refresh(account)

    assert account.archived is False

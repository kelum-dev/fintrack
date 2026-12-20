"""Changing the base currency, which is only allowed until the User has an Account."""

import threading
import uuid
from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.accounts import service as accounts
from app.accounts.models import Account
from app.database import get_session_factory
from app.users import service as users
from app.users.models import User
from tests.helpers import add_account, sign_up


def test_the_base_currency_can_change_before_the_first_account(client: TestClient) -> None:
    sign_up(client, base_currency="AUD")

    response = client.patch("/api/users/me", json={"base_currency": "LKR"})

    assert response.status_code == 200
    assert response.json()["base_currency"] == "LKR"
    assert client.get("/api/users/me").json()["base_currency"] == "LKR"


def test_the_base_currency_cannot_change_once_there_is_an_account(client: TestClient) -> None:
    sign_up(client, base_currency="AUD")
    add_account(client)

    response = client.patch("/api/users/me", json={"base_currency": "LKR"})

    assert response.status_code == 409
    assert response.json()["code"] == "base_currency_locked"
    assert client.get("/api/users/me").json()["base_currency"] == "AUD"


def test_an_archived_account_still_locks_the_base_currency(client: TestClient) -> None:
    sign_up(client)
    account_id = add_account(client).json()["id"]
    client.patch(f"/api/accounts/{account_id}", json={"archived": True})

    assert client.patch("/api/users/me", json={"base_currency": "LKR"}).status_code == 409


def test_an_unlisted_currency_is_refused(client: TestClient) -> None:
    sign_up(client)

    response = client.patch("/api/users/me", json={"base_currency": "JPY"})

    assert response.status_code == 422
    assert response.json()["fields"] == ["base_currency"]


def test_changing_the_base_currency_needs_a_login(client: TestClient) -> None:
    response = client.patch("/api/users/me", json={"base_currency": "LKR"})

    assert response.status_code == 401


def test_showing_the_user_needs_a_login(client: TestClient) -> None:
    assert client.get("/api/users/me").status_code == 401


# Two requests at the same moment. These need real, separate database connections that commit,
# so they don't use the usual test sessions, and they delete what they saved afterwards.


@pytest.fixture
def committed_user() -> Iterator[int]:
    factory = get_session_factory()
    with factory.begin() as session:
        user = User(
            email=f"race-{uuid.uuid4().hex}@example.com",
            password_hash="not-a-real-hash",
            base_currency="AUD",
        )
        session.add(user)
        session.flush()
        user_id = user.id
    yield user_id
    with factory.begin() as session:
        session.execute(delete(Account).where(Account.user_id == user_id))
        session.execute(delete(User).where(User.id == user_id))


def change_currency_in_another_thread(user_id: int) -> tuple[threading.Thread, list[str]]:
    outcome: list[str] = []

    def change() -> None:
        with get_session_factory().begin() as session:
            try:
                users.change_base_currency(session, user_id, "LKR")
                outcome.append("changed")
            except users.BaseCurrencyLocked:
                outcome.append("locked")

    thread = threading.Thread(target=change)
    thread.start()
    return thread, outcome


def base_currency(user_id: int) -> str:
    with get_session_factory()() as session:
        user = session.get(User, user_id)
        assert user is not None
        return user.base_currency


def test_a_currency_change_waits_for_a_first_account_being_added(committed_user: int) -> None:
    with get_session_factory().begin() as adding:
        accounts.add_account(
            adding, committed_user, name="Everyday", type="checking", opening_balance=Decimal(0)
        )
        # The Account is added but not yet saved. The change starts now and must wait for it.
        thread, outcome = change_currency_in_another_thread(committed_user)
        thread.join(timeout=1)
        assert thread.is_alive(), "the change didn't wait for the Account being added"

    thread.join(timeout=10)
    assert outcome == ["locked"]
    assert base_currency(committed_user) == "AUD"


def test_a_first_account_waits_for_a_currency_change(committed_user: int) -> None:
    with get_session_factory().begin() as changing:
        users.change_base_currency(changing, committed_user, "LKR")

        result: list[str] = []

        def add() -> None:
            with get_session_factory().begin() as session:
                accounts.add_account(
                    session,
                    committed_user,
                    name="Everyday",
                    type="checking",
                    opening_balance=Decimal(0),
                )
                result.append("added")

        thread = threading.Thread(target=add)
        thread.start()
        thread.join(timeout=1)
        assert thread.is_alive(), "the Account didn't wait for the currency change"

    thread.join(timeout=10)
    assert result == ["added"]
    # The change was saved first, so the Account is in the new currency.
    assert base_currency(committed_user) == "LKR"

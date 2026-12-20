"""Managing Accounts, through the API against the real database."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.helpers import add_account, sign_up


@pytest.fixture
def ada(make_client: Callable[[], TestClient]) -> TestClient:
    client = make_client()
    sign_up(client, email="ada@example.com")
    return client


@pytest.fixture
def ben(make_client: Callable[[], TestClient]) -> TestClient:
    client = make_client()
    sign_up(client, email="ben@example.com")
    return client


# Adding


def test_adding_an_account_returns_it(ada: TestClient) -> None:
    response = ada.post(
        "/api/accounts",
        json={"name": "Everyday", "type": "checking", "opening_balance": "500"},
    )

    assert response.status_code == 201
    account = response.json()
    assert set(account) == {"id", "name", "type", "opening_balance", "archived"}
    assert account["name"] == "Everyday"
    assert account["type"] == "checking"
    assert account["opening_balance"] == "500.00"
    assert account["archived"] is False
    assert ada.get(f"/api/accounts/{account['id']}").json() == account


@pytest.mark.parametrize("account_type", ["checking", "savings", "credit_card", "cash"])
def test_each_account_type_is_accepted(ada: TestClient, account_type: str) -> None:
    assert add_account(ada, type=account_type).status_code == 201


def test_money_owed_is_a_negative_opening_balance(ada: TestClient) -> None:
    response = add_account(ada, type="credit_card", opening_balance="-1234.56")

    assert response.json()["opening_balance"] == "-1234.56"


def test_the_opening_balance_defaults_to_zero(ada: TestClient) -> None:
    response = ada.post("/api/accounts", json={"name": "Wallet", "type": "cash"})

    assert response.json()["opening_balance"] == "0.00"


def test_the_name_is_saved_without_surrounding_spaces(ada: TestClient) -> None:
    assert add_account(ada, name="  Everyday  ").json()["name"] == "Everyday"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("opening_balance", "12.345"),
        ("opening_balance", 12.5),
        ("opening_balance", "1000000000000"),
        ("type", "investment"),
        ("name", ""),
        ("name", "   "),
        ("name", "x" * 101),
    ],
)
def test_invalid_details_are_refused_and_named(ada: TestClient, field: str, value: Any) -> None:
    response = add_account(ada, **{field: value})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


def test_a_name_can_be_used_only_once_per_user_ignoring_case(
    ada: TestClient, ben: TestClient
) -> None:
    add_account(ada, name="Everyday")

    response = add_account(ada, name="EVERYDAY")

    assert response.status_code == 409
    assert response.json()["code"] == "account_name_taken"
    # Another User may use the same name.
    assert add_account(ben, name="Everyday").status_code == 201


# Listing


def test_the_list_shows_the_users_accounts_by_name(ada: TestClient, ben: TestClient) -> None:
    add_account(ada, name="Savings")
    add_account(ada, name="everyday")
    add_account(ben, name="Ben's")

    names = [account["name"] for account in ada.get("/api/accounts").json()]

    assert names == ["everyday", "Savings"]


def test_archived_accounts_are_left_out_of_the_normal_list(ada: TestClient) -> None:
    kept = add_account(ada, name="Everyday").json()
    old = add_account(ada, name="Old card").json()
    ada.patch(f"/api/accounts/{old['id']}", json={"archived": True})

    normal = ada.get("/api/accounts").json()
    everything = ada.get("/api/accounts", params={"include_archived": True}).json()

    assert [account["id"] for account in normal] == [kept["id"]]
    assert {account["id"] for account in everything} == {kept["id"], old["id"]}


# Changing


def test_an_account_can_be_changed(ada: TestClient) -> None:
    account_id = add_account(ada, name="Everyday", type="checking").json()["id"]

    response = ada.patch(
        f"/api/accounts/{account_id}",
        json={"name": "Bills", "type": "savings", "opening_balance": "-20.10"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": account_id,
        "name": "Bills",
        "type": "savings",
        "opening_balance": "-20.10",
        "archived": False,
    }
    assert ada.get(f"/api/accounts/{account_id}").json() == response.json()


def test_a_change_leaves_other_details_alone(ada: TestClient) -> None:
    account_id = add_account(ada, name="Everyday", opening_balance="10").json()["id"]

    response = ada.patch(f"/api/accounts/{account_id}", json={"name": "Bills"})

    assert response.json()["opening_balance"] == "10.00"


def test_an_account_can_be_archived_and_restored(ada: TestClient) -> None:
    account_id = add_account(ada).json()["id"]

    archived = ada.patch(f"/api/accounts/{account_id}", json={"archived": True})
    restored = ada.patch(f"/api/accounts/{account_id}", json={"archived": False})

    assert archived.json()["archived"] is True
    assert restored.json()["archived"] is False
    assert [account["id"] for account in ada.get("/api/accounts").json()] == [account_id]


def test_renaming_to_a_name_in_use_is_refused(ada: TestClient) -> None:
    add_account(ada, name="Everyday")
    account_id = add_account(ada, name="Bills").json()["id"]

    response = ada.patch(f"/api/accounts/{account_id}", json={"name": "everyday"})

    assert response.status_code == 409
    assert response.json()["code"] == "account_name_taken"


def test_renaming_an_account_to_its_own_name_in_another_case_works(ada: TestClient) -> None:
    account_id = add_account(ada, name="Everyday").json()["id"]

    response = ada.patch(f"/api/accounts/{account_id}", json={"name": "EVERYDAY"})

    assert response.status_code == 200


@pytest.mark.parametrize("field", ["name", "type", "opening_balance", "archived"])
def test_a_detail_cannot_be_removed(ada: TestClient, field: str) -> None:
    account_id = add_account(ada).json()["id"]

    response = ada.patch(f"/api/accounts/{account_id}", json={field: None})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


# Deleting


def test_an_account_can_be_deleted(ada: TestClient) -> None:
    account_id = add_account(ada).json()["id"]

    response = ada.delete(f"/api/accounts/{account_id}")

    assert response.status_code == 204
    assert ada.get(f"/api/accounts/{account_id}").status_code == 404
    assert ada.get("/api/accounts").json() == []


# Another User's Accounts, and ones that don't exist


ROUTES_FOR_ONE_ACCOUNT = [
    ("GET", None),
    ("PATCH", {"name": "Mine now"}),
    ("DELETE", None),
]


@pytest.mark.parametrize(("method", "body"), ROUTES_FOR_ONE_ACCOUNT)
def test_another_users_account_looks_like_one_that_does_not_exist(
    ada: TestClient, ben: TestClient, method: str, body: dict[str, str] | None
) -> None:
    account_id = add_account(ada, name="Everyday").json()["id"]

    theirs = ben.request(method, f"/api/accounts/{account_id}", json=body)
    missing = ben.request(method, f"/api/accounts/{account_id + 1000}", json=body)

    assert theirs.status_code == missing.status_code == 404
    assert {**theirs.json(), "request_number": ""} == {**missing.json(), "request_number": ""}
    # Nothing changed for Ada.
    assert ada.get(f"/api/accounts/{account_id}").json()["name"] == "Everyday"


def test_the_list_never_shows_another_users_accounts(ada: TestClient, ben: TestClient) -> None:
    add_account(ada)

    assert ben.get("/api/accounts").json() == []
    assert ben.get("/api/accounts", params={"include_archived": True}).json() == []


# A missing login


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/accounts"),
        ("POST", "/api/accounts"),
        ("GET", "/api/accounts/1"),
        ("PATCH", "/api/accounts/1"),
        ("DELETE", "/api/accounts/1"),
    ],
)
def test_every_route_needs_a_login(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json={})

    assert response.status_code == 401
    assert response.json()["code"] == "not_logged_in"

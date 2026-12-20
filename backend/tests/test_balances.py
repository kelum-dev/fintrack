"""What Transactions do to the Account and Category they refer to."""

import pytest
from fastapi.testclient import TestClient

from tests.helpers import add_account, add_category, add_transaction


@pytest.fixture
def account_id(ada: TestClient) -> int:
    """An Account of Ada's that opened with 100.00."""
    return int(add_account(ada, opening_balance="100.00").json()["id"])


def balance(client: TestClient, account_id: int) -> str:
    return str(client.get(f"/api/accounts/{account_id}").json()["balance"])


# An Account's balance


def test_an_account_without_transactions_has_its_opening_balance(ada: TestClient) -> None:
    assert add_account(ada, opening_balance="-20.10").json()["balance"] == "-20.10"


def test_the_balance_follows_every_change_to_the_transactions(
    ada: TestClient, account_id: int
) -> None:
    savings = add_account(ada, name="Savings", opening_balance="0").json()["id"]
    add_transaction(ada, account_id, amount="0.10")
    add_transaction(ada, account_id, amount="0.20")
    coffee = add_transaction(ada, account_id, amount="-4.00").json()["id"]
    assert balance(ada, account_id) == "96.30"

    ada.patch(f"/api/transactions/{coffee}", json={"amount": "-5.00"})
    assert balance(ada, account_id) == "95.30"

    ada.patch(f"/api/transactions/{coffee}", json={"account_id": savings})
    assert balance(ada, account_id) == "100.30"
    assert balance(ada, savings) == "-5.00"

    ada.delete(f"/api/transactions/{coffee}")
    assert balance(ada, savings) == "0.00"


def test_the_list_shows_each_accounts_own_balance(
    ada: TestClient, ben: TestClient, account_id: int
) -> None:
    add_account(ada, name="Savings", opening_balance="50.00")
    add_transaction(ada, account_id, amount="-4.00")
    add_transaction(ben, add_account(ben).json()["id"], amount="-30.00")

    accounts = ada.get("/api/accounts").json()

    assert [(account["name"], account["balance"]) for account in accounts] == [
        ("Everyday", "96.00"),
        ("Savings", "50.00"),
    ]


def test_changing_the_opening_balance_moves_the_balance(ada: TestClient, account_id: int) -> None:
    add_transaction(ada, account_id, amount="-4.00")

    response = ada.patch(f"/api/accounts/{account_id}", json={"opening_balance": "10.00"})

    assert response.json()["balance"] == "6.00"


def test_a_balance_can_be_larger_than_any_one_amount(ada: TestClient, account_id: int) -> None:
    for _ in range(2):
        add_transaction(ada, account_id, amount="999999999999.99")

    assert balance(ada, account_id) == "2000000000099.98"


# Deleting an Account or a Category


def test_an_account_with_transactions_cannot_be_deleted(ada: TestClient, account_id: int) -> None:
    transaction = add_transaction(ada, account_id).json()["id"]

    refused = ada.delete(f"/api/accounts/{account_id}")

    assert refused.status_code == 409
    assert refused.json()["code"] == "account_has_transactions"
    assert balance(ada, account_id) == "96.00"
    # Once the last Transaction is gone, the Account can go too.
    ada.delete(f"/api/transactions/{transaction}")
    assert ada.delete(f"/api/accounts/{account_id}").status_code == 204


def test_deleting_a_category_leaves_its_transactions_uncategorized(
    ada: TestClient, account_id: int
) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]
    transaction = add_transaction(ada, account_id, category_id=hobbies).json()

    assert ada.delete(f"/api/categories/{hobbies}").status_code == 204

    after = ada.get(f"/api/transactions/{transaction['id']}").json()
    assert after == transaction | {"category_id": None}

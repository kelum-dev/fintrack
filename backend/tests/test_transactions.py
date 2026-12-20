"""Recording and correcting Transactions, through the API against the real database."""

import datetime as dt

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.helpers import add_account, add_category, add_transaction, category_id


@pytest.fixture
def account_id(ada: TestClient) -> int:
    """An Account of Ada's that opened with 100.00."""
    return int(add_account(ada, opening_balance="100.00").json()["id"])


# Adding and viewing


def test_adding_a_transaction_returns_it(ada: TestClient, account_id: int) -> None:
    eating_out = category_id(ada, "Eating out")

    response = ada.post(
        "/api/transactions",
        json={
            "account_id": account_id,
            "date": "2026-11-03",
            "amount": "-4.5",
            "description": "  SQ *BEANS 0231  ",
            "merchant": "Beans",
            "category_id": eating_out,
            "note": "With Ben",
        },
    )

    assert response.status_code == 201
    transaction = response.json()
    assert transaction == {
        "id": transaction["id"],
        "account_id": account_id,
        "date": "2026-11-03",
        "amount": "-4.50",
        "description": "SQ *BEANS 0231",
        "merchant": "Beans",
        "category_id": eating_out,
        "note": "With Ben",
        "transfer_id": None,
    }
    assert ada.get(f"/api/transactions/{transaction['id']}").json() == transaction


def test_merchant_category_and_note_are_optional(ada: TestClient, account_id: int) -> None:
    response = add_transaction(ada, account_id)

    assert response.status_code == 201
    transaction = response.json()
    assert transaction["merchant"] is None
    assert transaction["category_id"] is None
    assert transaction["note"] is None


def test_money_in_is_a_positive_amount(ada: TestClient, account_id: int) -> None:
    response = add_transaction(ada, account_id, amount="2500", description="Pay")

    assert response.json()["amount"] == "2500.00"


def test_todays_date_is_accepted_wherever_the_user_is(ada: TestClient, account_id: int) -> None:
    furthest_ahead = dt.datetime.now(dt.timezone(dt.timedelta(hours=14))).date()

    assert add_transaction(ada, account_id, date=str(furthest_ahead)).status_code == 201


def test_a_future_date_is_refused(ada: TestClient, account_id: int) -> None:
    # Two days ahead of UTC is the future in every time zone.
    future = dt.datetime.now(dt.UTC).date() + dt.timedelta(days=2)

    response = add_transaction(ada, account_id, date=str(future))

    assert response.status_code == 422
    assert response.json()["code"] == "future_date"
    assert response.json()["fields"] == ["date"]


INVALID_DETAILS = [
    ("amount", "0"),
    ("amount", "-0.00"),
    ("amount", "-4.005"),
    ("amount", -4.5),
    ("date", "2026-02-30"),
    ("date", "03/11/2026"),
    ("date", "2026-11-03T00:00:00"),  # a date has no time
    ("date", 1762128000),  # seconds since 1970, which Pydantic would otherwise accept
    ("date", "1762128000"),
    ("description", "   "),
    ("description", "x" * 501),
    ("description", "a\0b"),
    ("merchant", "x" * 101),
    ("note", "x" * 1001),
    ("note", "a\0b"),
    ("account_id", 2**63),  # one more than the database can hold
    ("category_id", 2**63),
]


@pytest.mark.parametrize(("field", "value"), INVALID_DETAILS)
def test_invalid_details_are_refused_and_named(
    ada: TestClient, account_id: int, field: str, value: object
) -> None:
    response = add_transaction(ada, account_id, **{field: value})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


def test_an_archived_account_refuses_new_transactions(ada: TestClient, account_id: int) -> None:
    ada.patch(f"/api/accounts/{account_id}", json={"archived": True})

    refused = add_transaction(ada, account_id)
    ada.patch(f"/api/accounts/{account_id}", json={"archived": False})
    accepted = add_transaction(ada, account_id)

    assert refused.status_code == 409
    assert refused.json()["code"] == "account_archived"
    assert accepted.status_code == 201


# Another User's data, and things that don't exist


def same_not_found(first: Response, second: Response) -> bool:
    """Whether both are a 404 and match in everything but the request number."""
    return bool(
        first.status_code == second.status_code == 404
        and {**first.json(), "request_number": ""} == {**second.json(), "request_number": ""}
    )


def test_a_transaction_cannot_be_added_to_another_users_account(
    ada: TestClient, ben: TestClient, account_id: int
) -> None:
    theirs = add_transaction(ben, account_id)
    missing = add_transaction(ben, account_id + 1000)

    assert same_not_found(theirs, missing)


def test_a_transaction_cannot_be_added_with_another_users_category(
    ada: TestClient, ben: TestClient
) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]
    bens_account = add_account(ben).json()["id"]

    theirs = add_transaction(ben, bens_account, category_id=hobbies)
    missing = add_transaction(ben, bens_account, category_id=hobbies + 1000)

    assert same_not_found(theirs, missing)


ROUTES_FOR_ONE_TRANSACTION = [
    ("GET", None),
    ("PATCH", {"note": "Mine now"}),
    ("DELETE", None),
]


@pytest.mark.parametrize(("method", "body"), ROUTES_FOR_ONE_TRANSACTION)
def test_another_users_transaction_looks_like_one_that_does_not_exist(
    ada: TestClient,
    ben: TestClient,
    account_id: int,
    method: str,
    body: dict[str, str] | None,
) -> None:
    transaction = add_transaction(ada, account_id).json()
    address = f"/api/transactions/{transaction['id']}"

    theirs = ben.request(method, address, json=body)
    missing = ben.request(method, f"/api/transactions/{transaction['id'] + 1000}", json=body)

    assert same_not_found(theirs, missing)
    # Nothing changed for Ada.
    assert ada.get(address).json() == transaction


def test_a_transaction_cannot_be_moved_to_another_users_account_or_category(
    ada: TestClient, ben: TestClient, account_id: int
) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]
    transaction = add_transaction(ben, add_account(ben).json()["id"]).json()
    address = f"/api/transactions/{transaction['id']}"

    for field, adas_id in [("account_id", account_id), ("category_id", hobbies)]:
        theirs = ben.patch(address, json={field: adas_id})
        missing = ben.patch(address, json={field: adas_id + 1000})

        assert same_not_found(theirs, missing)
    assert ben.get(address).json() == transaction


# Changing


def test_every_detail_can_be_changed(ada: TestClient, account_id: int) -> None:
    transaction_id = add_transaction(ada, account_id).json()["id"]
    changes = {
        "account_id": add_account(ada, name="Savings").json()["id"],
        "date": "2026-10-31",
        "amount": "12.00",
        "description": "Refund",
        "merchant": "Beans",
        "category_id": category_id(ada, "Eating out"),
        "note": "Wrong order",
    }

    response = ada.patch(f"/api/transactions/{transaction_id}", json=changes)

    assert response.status_code == 200
    assert response.json() == {"id": transaction_id, "transfer_id": None} | changes
    assert ada.get(f"/api/transactions/{transaction_id}").json() == response.json()


def test_a_change_leaves_other_details_alone(ada: TestClient, account_id: int) -> None:
    transaction = add_transaction(ada, account_id, merchant="Beans", note="With Ben").json()

    response = ada.patch(f"/api/transactions/{transaction['id']}", json={"amount": "-5.00"})

    assert response.json() == transaction | {"amount": "-5.00"}


def test_optional_details_can_be_removed(ada: TestClient, account_id: int) -> None:
    transaction = add_transaction(
        ada, account_id, merchant="Beans", note="With Ben", category_id=category_id(ada, "Food")
    ).json()
    nothing = {"merchant": None, "category_id": None, "note": None}

    response = ada.patch(f"/api/transactions/{transaction['id']}", json=nothing)

    assert response.status_code == 200
    assert response.json() == transaction | nothing


@pytest.mark.parametrize("field", ["account_id", "date", "amount", "description"])
def test_a_required_detail_cannot_be_removed(ada: TestClient, account_id: int, field: str) -> None:
    transaction_id = add_transaction(ada, account_id).json()["id"]

    response = ada.patch(f"/api/transactions/{transaction_id}", json={field: None})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


@pytest.mark.parametrize(("field", "value"), [*INVALID_DETAILS, ("date", "9999-12-31")])
def test_a_change_follows_the_same_rules_as_adding(
    ada: TestClient, account_id: int, field: str, value: object
) -> None:
    transaction = add_transaction(ada, account_id).json()
    address = f"/api/transactions/{transaction['id']}"

    response = ada.patch(address, json={field: value})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]
    assert ada.get(address).json() == transaction


def test_a_transaction_cannot_be_moved_to_an_archived_account(
    ada: TestClient, account_id: int
) -> None:
    old = add_account(ada, name="Old card").json()["id"]
    ada.patch(f"/api/accounts/{old}", json={"archived": True})
    transaction_id = add_transaction(ada, account_id).json()["id"]

    response = ada.patch(f"/api/transactions/{transaction_id}", json={"account_id": old})

    assert response.status_code == 409
    assert response.json()["code"] == "account_archived"


def test_an_archived_accounts_transactions_can_still_be_corrected_and_deleted(
    ada: TestClient, account_id: int
) -> None:
    address = f"/api/transactions/{add_transaction(ada, account_id).json()['id']}"
    ada.patch(f"/api/accounts/{account_id}", json={"archived": True})

    # Naming the Account it is already in doesn't make it a new Transaction there.
    corrected = ada.patch(address, json={"account_id": account_id, "amount": "-5.00"})

    assert corrected.status_code == 200
    assert corrected.json()["amount"] == "-5.00"
    assert ada.delete(address).status_code == 204


# Deleting


def test_a_transaction_is_deleted_permanently(ada: TestClient, account_id: int) -> None:
    address = f"/api/transactions/{add_transaction(ada, account_id).json()['id']}"

    assert ada.delete(address).status_code == 204
    assert ada.get(address).status_code == 404
    assert ada.delete(address).status_code == 404


# A missing login


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/transactions"),
        ("POST", "/api/transactions"),
        ("GET", "/api/transactions/1"),
        ("PATCH", "/api/transactions/1"),
        ("DELETE", "/api/transactions/1"),
    ],
)
def test_every_route_needs_a_login(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json={})

    assert response.status_code == 401
    assert response.json()["code"] == "not_logged_in"

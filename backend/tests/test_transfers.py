"""Recording and correcting Transfers, through the API against the real database."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.helpers import add_account, add_transaction, add_transfer


@pytest.fixture
def everyday(ada: TestClient) -> int:
    """An Account of Ada's that opened with 100.00."""
    return int(add_account(ada, name="Everyday", opening_balance="100.00").json()["id"])


@pytest.fixture
def savings(ada: TestClient) -> int:
    """An Account of Ada's that opened with 1000.00."""
    return int(add_account(ada, name="Savings", opening_balance="1000.00").json()["id"])


def balances(client: TestClient) -> dict[str, str]:
    accounts = client.get("/api/accounts", params={"include_archived": True}).json()
    return {account["name"]: account["balance"] for account in accounts}


def listed(client: TestClient) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = client.get("/api/transactions").json()["items"]
    return items


# Adding and viewing


def test_adding_a_transfer_returns_it(ada: TestClient, everyday: int, savings: int) -> None:
    response = ada.post(
        "/api/transfers",
        json={
            "from_account_id": everyday,
            "to_account_id": savings,
            "date": "2026-11-03",
            "amount": "40.5",
            "note": "  For the holiday  ",
        },
    )

    assert response.status_code == 201
    transfer = response.json()
    assert transfer == {
        "id": transfer["id"],
        "from_account_id": everyday,
        "to_account_id": savings,
        "date": "2026-11-03",
        "amount": "40.50",
        "note": "For the holiday",
    }
    assert ada.get(f"/api/transfers/{transfer['id']}").json() == transfer


def test_the_note_is_optional(ada: TestClient, everyday: int, savings: int) -> None:
    assert add_transfer(ada, everyday, savings).json()["note"] is None


def test_a_transfer_moves_money_without_changing_the_sum(
    ada: TestClient, everyday: int, savings: int
) -> None:
    add_transfer(ada, everyday, savings, amount="40.00")

    # 100.00 + 1000.00 before, and 60.00 + 1040.00 after.
    assert balances(ada) == {"Everyday": "60.00", "Savings": "1040.00"}


def test_both_transactions_appear_in_the_list(ada: TestClient, everyday: int, savings: int) -> None:
    transfer = add_transfer(ada, everyday, savings, note="For the holiday").json()

    items = listed(ada)

    shared = {
        "date": "2026-11-03",
        "description": "Transfer",
        "merchant": None,
        "category_id": None,
        "note": "For the holiday",
        "transfer_id": transfer["id"],
    }
    assert [{k: v for k, v in item.items() if k != "id"} for item in items] == [
        shared | {"account_id": savings, "amount": "40.00"},
        shared | {"account_id": everyday, "amount": "-40.00"},
    ]


def test_an_ordinary_transaction_has_no_transfer(ada: TestClient, everyday: int) -> None:
    assert add_transaction(ada, everyday).json()["transfer_id"] is None


def test_if_the_second_transaction_fails_the_first_is_not_kept(
    ada: TestClient, everyday: int, savings: int, session: Session
) -> None:
    # Makes PostgreSQL refuse money in, which is saved second. It's undone after the test.
    session.execute(
        text("ALTER TABLE transactions ADD CONSTRAINT no_money_in CHECK (amount < 0) NOT VALID")
    )
    session.commit()

    assert add_transaction(ada, everyday, amount="-1.00").status_code == 201
    assert add_transfer(ada, everyday, savings).status_code == 500
    assert balances(ada) == {"Everyday": "99.00", "Savings": "1000.00"}
    assert session.scalar(text("SELECT count(*) FROM transfers")) == 0


INVALID_DETAILS = [
    ("amount", "0"),
    ("amount", "-40.00"),  # the two Accounts say which way the money goes
    ("amount", "4.005"),
    ("date", "03/11/2026"),
    ("date", "9999-12-31"),
    ("note", "x" * 1001),
    ("from_account_id", 2**63),
    ("to_account_id", "savings"),
    ("category_id", 1),  # a Transfer has no Category
]


@pytest.mark.parametrize(("field", "value"), INVALID_DETAILS)
def test_invalid_details_are_refused_and_named(
    ada: TestClient, everyday: int, savings: int, field: str, value: object
) -> None:
    response = add_transfer(ada, everyday, savings, **{field: value})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


def test_the_two_accounts_must_be_different(ada: TestClient, everyday: int) -> None:
    response = add_transfer(ada, everyday, everyday)

    assert response.status_code == 422
    assert response.json()["code"] == "same_account"
    assert response.json()["fields"] == ["from_account_id", "to_account_id"]


@pytest.mark.parametrize("archived", ["Everyday", "Savings"])
def test_an_archived_account_refuses_new_transfers_either_way(
    ada: TestClient, everyday: int, savings: int, archived: str
) -> None:
    account_id = {"Everyday": everyday, "Savings": savings}[archived]
    ada.patch(f"/api/accounts/{account_id}", json={"archived": True})

    response = add_transfer(ada, everyday, savings)

    assert response.status_code == 409
    assert response.json()["code"] == "account_archived"
    assert listed(ada) == []


# Changing


def test_every_detail_can_be_changed(ada: TestClient, everyday: int, savings: int) -> None:
    wallet = add_account(ada, name="Wallet", opening_balance="0").json()["id"]
    transfer_id = add_transfer(ada, everyday, savings).json()["id"]
    changes = {
        "from_account_id": savings,
        "to_account_id": wallet,
        "date": "2026-10-31",
        "amount": "25.00",
        "note": "Cash",
    }

    response = ada.patch(f"/api/transfers/{transfer_id}", json=changes)

    assert response.status_code == 200
    assert response.json() == {"id": transfer_id} | changes
    assert ada.get(f"/api/transfers/{transfer_id}").json() == response.json()
    assert balances(ada) == {"Everyday": "100.00", "Savings": "975.00", "Wallet": "25.00"}
    # Both Transactions follow.
    assert [(item["date"], item["note"]) for item in listed(ada)] == [("2026-10-31", "Cash")] * 2


def test_a_change_leaves_other_details_alone(ada: TestClient, everyday: int, savings: int) -> None:
    transfer = add_transfer(ada, everyday, savings, note="For the holiday").json()

    response = ada.patch(f"/api/transfers/{transfer['id']}", json={"amount": "50.00"})

    assert response.json() == transfer | {"amount": "50.00"}
    assert balances(ada) == {"Everyday": "50.00", "Savings": "1050.00"}


def test_the_direction_can_be_turned_around(ada: TestClient, everyday: int, savings: int) -> None:
    transfer_id = add_transfer(ada, everyday, savings).json()["id"]

    response = ada.patch(
        f"/api/transfers/{transfer_id}",
        json={"from_account_id": savings, "to_account_id": everyday},
    )

    assert response.status_code == 200
    assert balances(ada) == {"Everyday": "140.00", "Savings": "960.00"}


def test_the_note_can_be_removed(ada: TestClient, everyday: int, savings: int) -> None:
    transfer_id = add_transfer(ada, everyday, savings, note="For the holiday").json()["id"]

    response = ada.patch(f"/api/transfers/{transfer_id}", json={"note": None})

    assert response.json()["note"] is None
    assert [item["note"] for item in listed(ada)] == [None, None]


@pytest.mark.parametrize("field", ["from_account_id", "to_account_id", "date", "amount"])
def test_a_required_detail_cannot_be_removed(
    ada: TestClient, everyday: int, savings: int, field: str
) -> None:
    transfer_id = add_transfer(ada, everyday, savings).json()["id"]

    response = ada.patch(f"/api/transfers/{transfer_id}", json={field: None})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


@pytest.mark.parametrize(("field", "value"), INVALID_DETAILS)
def test_a_change_follows_the_same_rules_as_adding(
    ada: TestClient, everyday: int, savings: int, field: str, value: object
) -> None:
    transfer = add_transfer(ada, everyday, savings).json()
    address = f"/api/transfers/{transfer['id']}"

    response = ada.patch(address, json={field: value})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]
    assert ada.get(address).json() == transfer


def test_a_change_cannot_make_both_accounts_the_same(
    ada: TestClient, everyday: int, savings: int
) -> None:
    transfer_id = add_transfer(ada, everyday, savings).json()["id"]

    response = ada.patch(f"/api/transfers/{transfer_id}", json={"to_account_id": everyday})

    assert response.status_code == 422
    assert response.json()["code"] == "same_account"


def test_archiving_an_account_stops_new_transfers_but_not_corrections(
    ada: TestClient, everyday: int, savings: int
) -> None:
    wallet = add_account(ada, name="Wallet").json()["id"]
    inside = add_transfer(ada, everyday, savings).json()["id"]
    outside = add_transfer(ada, everyday, wallet).json()["id"]
    ada.patch(f"/api/accounts/{savings}", json={"archived": True})

    corrected = ada.patch(f"/api/transfers/{inside}", json={"amount": "50.00"})
    moved_in = ada.patch(f"/api/transfers/{outside}", json={"to_account_id": savings})

    assert corrected.status_code == 200
    assert moved_in.status_code == 409
    assert moved_in.json()["code"] == "account_archived"
    assert ada.delete(f"/api/transfers/{inside}").status_code == 204


# Deleting


def test_deleting_a_transfer_deletes_both_transactions(
    ada: TestClient, everyday: int, savings: int
) -> None:
    kept = add_transaction(ada, everyday, amount="-1.00").json()
    address = f"/api/transfers/{add_transfer(ada, everyday, savings).json()['id']}"

    assert ada.delete(address).status_code == 204

    assert listed(ada) == [kept]
    assert balances(ada) == {"Everyday": "99.00", "Savings": "1000.00"}
    assert ada.get(address).status_code == 404
    assert ada.delete(address).status_code == 404


# Its two Transactions


@pytest.mark.parametrize(
    ("method", "body"),
    [
        ("PATCH", {"amount": "-1.00"}),
        ("PATCH", {"category_id": 1}),
        ("PATCH", {"note": "Only here"}),
        ("DELETE", None),
    ],
)
def test_one_transaction_of_a_transfer_cannot_be_changed_or_deleted(
    ada: TestClient, everyday: int, savings: int, method: str, body: dict[str, object] | None
) -> None:
    add_transfer(ada, everyday, savings)
    before = listed(ada)

    for transaction in before:
        address = f"/api/transactions/{transaction['id']}"
        response = ada.request(method, address, json=body)

        assert response.status_code == 409
        assert response.json()["code"] == "part_of_transfer"
        assert ada.get(address).json() == transaction
    assert listed(ada) == before


# Another User's Transfers and Accounts, and ones that don't exist


def same_not_found(first: Response, second: Response) -> bool:
    """Whether both are a 404 and match in everything but the request number."""
    return bool(
        first.status_code == second.status_code == 404
        and {**first.json(), "request_number": ""} == {**second.json(), "request_number": ""}
    )


@pytest.mark.parametrize(
    ("method", "body"), [("GET", None), ("PATCH", {"note": "Mine now"}), ("DELETE", None)]
)
def test_another_users_transfer_looks_like_one_that_does_not_exist(
    ada: TestClient,
    ben: TestClient,
    everyday: int,
    savings: int,
    method: str,
    body: dict[str, str] | None,
) -> None:
    transfer = add_transfer(ada, everyday, savings).json()

    theirs = ben.request(method, f"/api/transfers/{transfer['id']}", json=body)
    missing = ben.request(method, f"/api/transfers/{transfer['id'] + 1000}", json=body)

    assert same_not_found(theirs, missing)
    # Nothing changed for Ada.
    assert ada.get(f"/api/transfers/{transfer['id']}").json() == transfer


def test_another_users_account_cannot_be_on_either_side(
    ada: TestClient, ben: TestClient, everyday: int
) -> None:
    bens = add_account(ben, name="Ben's").json()["id"]
    bens_other = add_account(ben, name="Ben's other").json()["id"]
    transfer = add_transfer(ben, bens, bens_other).json()
    address = f"/api/transfers/{transfer['id']}"
    missing = everyday + 1000

    assert same_not_found(add_transfer(ben, bens, everyday), add_transfer(ben, bens, missing))
    assert same_not_found(add_transfer(ben, everyday, bens), add_transfer(ben, missing, bens))
    for field in ["from_account_id", "to_account_id"]:
        assert same_not_found(
            ben.patch(address, json={field: everyday}), ben.patch(address, json={field: missing})
        )
    assert ben.get(address).json() == transfer
    assert balances(ada) == {"Everyday": "100.00"}


# A missing login


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/transfers"),
        ("GET", "/api/transfers/1"),
        ("PATCH", "/api/transfers/1"),
        ("DELETE", "/api/transfers/1"),
    ],
)
def test_every_route_needs_a_login(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json={})

    assert response.status_code == 401
    assert response.json()["code"] == "not_logged_in"

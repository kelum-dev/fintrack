"""Browsing and filtering Transactions, through the API against the real database."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.helpers import add_account, add_category, add_transaction, category_id


@pytest.fixture
def account_id(ada: TestClient) -> int:
    return int(add_account(ada).json()["id"])


def browse(client: TestClient, **query: object) -> dict[str, Any]:
    response = client.get("/api/transactions", params={k: str(v) for k, v in query.items()})
    assert response.status_code == 200, response.text
    reply: dict[str, Any] = response.json()
    return reply


def descriptions(reply: dict[str, Any]) -> list[str]:
    return [item["description"] for item in reply["items"]]


# Order and pages


def test_a_user_without_transactions_sees_an_empty_list(ada: TestClient) -> None:
    assert browse(ada) == {"items": [], "total": 0, "page": 1, "page_size": 50}


def test_the_list_shows_whole_transactions_with_the_newest_first(
    ada: TestClient, account_id: int
) -> None:
    middle = add_transaction(ada, account_id, date="2026-11-02").json()
    newest = add_transaction(ada, account_id, date="2026-11-03").json()
    oldest = add_transaction(ada, account_id, date="2025-12-31").json()

    assert browse(ada)["items"] == [newest, middle, oldest]


def test_a_page_has_50_transactions_unless_asked_otherwise(
    ada: TestClient, account_id: int
) -> None:
    for _ in range(51):
        add_transaction(ada, account_id)

    first, second = browse(ada), browse(ada, page=2)
    everything = browse(ada, page_size=200)

    assert (len(first["items"]), first["total"]) == (50, 51)
    assert (len(second["items"]), second["total"], second["page"]) == (1, 51, 2)
    assert (len(everything["items"]), everything["page_size"]) == (51, 200)


def test_transactions_that_share_a_date_keep_their_order_between_pages(
    ada: TestClient, account_id: int
) -> None:
    added = [add_transaction(ada, account_id).json()["id"] for _ in range(7)]
    # Correcting one makes PostgreSQL store it elsewhere, which changes the order it finds them in.
    ada.patch(f"/api/transactions/{added[2]}", json={"note": "Corrected"})

    pages = [browse(ada, page=page, page_size=3) for page in [1, 2, 3]]

    # The one added last comes first.
    assert [item["id"] for page in pages for item in page["items"]] == added[::-1]


def test_a_page_after_the_last_is_empty_but_still_has_the_total(
    ada: TestClient, account_id: int
) -> None:
    add_transaction(ada, account_id)

    assert browse(ada, page=9) == {"items": [], "total": 1, "page": 9, "page_size": 50}


@pytest.mark.parametrize(
    ("field", "value"),
    [("page", 0), ("page", 2**63), ("page_size", 0), ("page_size", 201), ("page", "two")],
)
def test_an_impossible_page_is_refused(ada: TestClient, field: str, value: object) -> None:
    response = ada.get("/api/transactions", params={field: str(value)})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


def test_a_user_sees_and_counts_only_their_own_transactions(
    ada: TestClient, ben: TestClient, account_id: int
) -> None:
    add_transaction(ada, account_id, description="Ada's")
    add_transaction(ben, add_account(ben).json()["id"], description="Ben's")

    reply = browse(ben)

    assert descriptions(reply) == ["Ben's"]
    assert reply["total"] == 1


def test_an_archived_accounts_transactions_stay_in_the_list(
    ada: TestClient, account_id: int
) -> None:
    add_transaction(ada, account_id)
    ada.patch(f"/api/accounts/{account_id}", json={"archived": True})

    assert browse(ada)["total"] == 1


# Filters


@pytest.fixture
def history(ada: TestClient, account_id: int) -> dict[str, int]:
    """Five Transactions of Ada's in two Accounts. Returns the ids the filters need."""
    ids = {
        "everyday": account_id,
        "savings": int(add_account(ada, name="Savings").json()["id"]),
        "food": category_id(ada, "Food"),
        "eating out": category_id(ada, "Eating out"),
        "salary": category_id(ada, "Salary"),
    }
    ids["snacks"] = int(add_category(ada, "Snacks", parent_id=ids["food"]).json()["id"])

    def add(description: str, date: str, amount: str, **details: object) -> None:
        response = add_transaction(
            ada, account_id, description=description, date=date, amount=amount, **details
        )
        assert response.status_code == 201

    add("PAY NOV", "2026-11-01", "2500.00", category_id=ids["salary"])
    add("SQ *BEANS", "2026-11-02", "-4.00", category_id=ids["eating out"], merchant="Blue Café")
    add("MARKET 100%", "2026-11-03", "-50.00", category_id=ids["food"])
    add("CRISPS_1", "2026-11-04", "-2.50", category_id=ids["snacks"])
    add("INTEREST", "2026-11-05", "1.20", account_id=ids["savings"])
    return ids


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        # Both ends of a range are included, and either can be left out.
        ({"date_from": "2026-11-02", "date_to": "2026-11-03"}, ["MARKET 100%", "SQ *BEANS"]),
        ({"date_from": "2026-11-05"}, ["INTEREST"]),
        ({"date_to": "2026-11-01"}, ["PAY NOV"]),
        ({"date_from": "2026-11-03", "date_to": "2026-11-02"}, []),
        # Amounts are signed, so -50.00 is less than -4.00.
        ({"amount_min": "-50.00", "amount_max": "-4"}, ["MARKET 100%", "SQ *BEANS"]),
        ({"amount_min": "0"}, ["INTEREST", "PAY NOV"]),
        ({"amount_max": "-4.01"}, ["MARKET 100%"]),
        # Text is found anywhere in the description or Merchant, ignoring case.
        ({"text": "beans"}, ["SQ *BEANS"]),
        ({"text": "CAFÉ"}, ["SQ *BEANS"]),
        ({"text": "interest "}, ["INTEREST"]),
        # These two mean "anything" to PostgreSQL, but a person means the character itself.
        ({"text": "%"}, ["MARKET 100%"]),
        ({"text": "_"}, ["CRISPS_1"]),
        ({"text": "nothing like this"}, []),
        # Combined, a Transaction must match every filter.
        ({"date_from": "2026-11-02", "amount_min": "0"}, ["INTEREST"]),
        ({"text": "s", "amount_max": "0", "date_to": "2026-11-03"}, ["SQ *BEANS"]),
    ],
)
def test_filters_keep_only_what_matches(
    ada: TestClient, history: dict[str, int], query: dict[str, str], expected: list[str]
) -> None:
    reply = browse(ada, **query)

    assert descriptions(reply) == expected
    assert reply["total"] == len(expected)


def test_the_list_can_show_one_account(ada: TestClient, history: dict[str, int]) -> None:
    assert descriptions(browse(ada, account_id=history["savings"])) == ["INTEREST"]


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        # Food's children are the system's Eating out and Ada's own Snacks.
        ("food", ["CRISPS_1", "MARKET 100%", "SQ *BEANS"]),
        ("eating out", ["SQ *BEANS"]),
        ("salary", ["PAY NOV"]),
    ],
)
def test_a_category_includes_its_children(
    ada: TestClient, history: dict[str, int], category: str, expected: list[str]
) -> None:
    assert descriptions(browse(ada, category_id=history[category])) == expected


def test_an_account_and_a_category_can_be_combined(
    ada: TestClient, history: dict[str, int]
) -> None:
    reply = browse(ada, account_id=history["savings"], category_id=history["food"])

    assert reply["total"] == 0


def test_the_total_counts_what_matches_on_every_page(
    ada: TestClient, history: dict[str, int]
) -> None:
    reply = browse(ada, amount_max="0", page_size=2, page=2)

    assert descriptions(reply) == ["SQ *BEANS"]
    assert reply["total"] == 3


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("date_from", "03/11/2026"),
        ("date_to", "1762128000"),
        ("amount_min", "4.005"),
        ("amount_max", "lots"),
        ("account_id", str(2**63)),
        ("category_id", "food"),
        ("text", " "),
        ("text", "a\0b"),
        ("acount_id", "1"),  # misspelled, so it would otherwise show every Account
    ],
)
def test_an_invalid_filter_is_refused_and_named(ada: TestClient, field: str, value: str) -> None:
    response = ada.get("/api/transactions", params={field: value})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


# Another User's data, and search text in the log


def test_a_filter_on_another_users_data_looks_like_one_on_nothing(
    ada: TestClient, ben: TestClient, history: dict[str, int]
) -> None:
    for field, adas_id in [("account_id", history["savings"]), ("category_id", history["snacks"])]:
        theirs = ben.get("/api/transactions", params={field: adas_id})
        missing = ben.get("/api/transactions", params={field: adas_id + 1000})

        assert theirs.status_code == missing.status_code == 404
        assert {**theirs.json(), "request_number": ""} == {**missing.json(), "request_number": ""}


def test_filters_never_find_another_users_transactions(
    ben: TestClient, history: dict[str, int]
) -> None:
    # Both Users can see the system Category Food, but each only their own Transactions in it.
    assert browse(ben, category_id=history["food"])["total"] == 0
    assert browse(ben, text="beans")["total"] == 0
    assert browse(ben, amount_max="0")["total"] == 0


def test_search_text_is_not_logged(
    ada: TestClient, log: Callable[[], list[dict[str, Any]]]
) -> None:
    browse(ada, text="secret-clinic")

    assert log()[-1]["route"] == "/api/transactions"
    assert "secret-clinic" not in str(log())

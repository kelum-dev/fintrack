import threading
from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy.orm import Session

from app.database import get_session_factory
from app.errors import add_error_handlers
from app.request_log import add_request_logging


def make_api() -> FastAPI:
    """An empty API with the real error replies and request log, for routes that fail on purpose."""
    api = FastAPI()
    add_error_handlers(api)
    add_request_logging(api)
    return api


PASSWORD = "plum-orbit-ladder-seven"


def sign_up(
    client: TestClient,
    email: str = "ada@example.com",
    password: str = PASSWORD,
    base_currency: str = "AUD",
) -> Response:
    return client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "base_currency": base_currency},
    )


def log_in(
    client: TestClient, email: str = "ada@example.com", password: str = PASSWORD
) -> Response:
    return client.post("/api/auth/login", json={"email": email, "password": password})


def add_account(client: TestClient, **details: object) -> Response:
    """Add an Account, with ordinary details unless the test gives its own."""
    defaults: dict[str, object] = {
        "name": "Everyday",
        "type": "checking",
        "opening_balance": "100.00",
    }
    return client.post("/api/accounts", json=defaults | details)


def add_category(client: TestClient, name: str, **details: object) -> Response:
    """Add a Category: a top-level one for spending, unless the test names a parent or kind."""
    if "parent_id" not in details:
        details = {"kind": "spending"} | details
    return client.post("/api/categories", json={"name": name} | details)


def category_id(client: TestClient, name: str) -> int:
    """The id of a Category the User can see, such as the system Category "Food"."""
    [found] = [
        category["id"]
        for category in client.get("/api/categories").json()
        if category["name"] == name
    ]
    return int(found)


def add_transaction(client: TestClient, account: int, **details: object) -> Response:
    """Add a Transaction, with ordinary details unless the test gives its own."""
    defaults: dict[str, object] = {
        "account_id": account,
        "date": "2026-11-03",
        "amount": "-4.00",
        "description": "Coffee",
    }
    return client.post("/api/transactions", json=defaults | details)


def add_transfer(
    client: TestClient, from_account: int, to_account: int, **details: object
) -> Response:
    """Add a Transfer, with ordinary details unless the test gives its own."""
    defaults: dict[str, object] = {
        "from_account_id": from_account,
        "to_account_id": to_account,
        "date": "2026-11-03",
        "amount": "40.00",
    }
    return client.post("/api/transfers", json=defaults | details)


# What a request does with its session.
Action = Callable[[Session], object]


def second_outcome(first: Action, second: Action) -> str:
    """Start `second` while `first` is done but not yet saved. Return "done", or the name of the
    rule that refused it."""
    outcome: list[str] = []

    def run() -> None:
        try:
            with get_session_factory().begin() as session:
                second(session)
            outcome.append("done")
        except Exception as error:
            outcome.append(type(error).__name__)

    with get_session_factory().begin() as session:
        first(session)
        thread = threading.Thread(target=run)
        thread.start()
        thread.join(timeout=1)
        waited = thread.is_alive()
    thread.join(timeout=10)
    assert waited, "the second request didn't wait for the first"
    [result] = outcome
    return result

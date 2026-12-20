"""The log line each request writes. Routes that fail on purpose are added to a fresh API."""

import io
import json
import logging
import logging.config
from collections.abc import Callable, Iterator
from datetime import datetime
from decimal import Decimal
from typing import Any

import pytest
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from uvicorn.config import LOGGING_CONFIG

from app.main import app
from app.request_log import configure_logging, json_handler
from tests.helpers import make_api

# Values that must never reach a log: a password, a cookie, an email, an amount, a description
# and search text.
PRIVATE = {
    "password": "correct-horse-battery",
    "cookie": "session-token-abc123",
    "email": "ada.lovelace@example.com",
    "amount": "-4321.98",
    "description": "PHARMACY ON MAIN ST",
    "search": "fertility-clinic",
}


class Purchase(BaseModel):
    email: str
    password: str = Field(min_length=100)
    amount: Decimal = Field(gt=0)
    description: str = Field(max_length=5)


@pytest.fixture(scope="module")
def client() -> TestClient:
    api = make_api()

    # Nested like the real API, where each feature's router sits inside the one for /api.
    items = APIRouter(prefix="/items")

    @items.get("/{item_id}")
    def show_item(item_id: int, text: str = "") -> str:
        return "an item"

    outer = APIRouter(prefix="/test")
    outer.include_router(items)
    api.include_router(outer)

    @api.post("/test/purchases")
    def buy(body: Purchase) -> str:
        return "bought"

    @api.post("/test/crash")
    def crash(body: dict[str, str]) -> str:
        raise RuntimeError(f"failed while saving {body}")

    return TestClient(api, raise_server_exceptions=False)


@pytest.fixture
def log() -> Iterator[Callable[[], list[dict[str, Any]]]]:
    """Copy what the API logs into memory, formatted exactly as it is for the real output."""
    stream = io.StringIO()
    handler = json_handler(stream)
    logger = logging.getLogger("app")
    logger.addHandler(handler)

    def lines() -> list[dict[str, Any]]:
        return [json.loads(line) for line in stream.getvalue().splitlines()]

    yield lines
    logger.removeHandler(handler)


def send_private_values(client: TestClient, method: str, path: str) -> int:
    response = client.request(
        method,
        path,
        params={"text": PRIVATE["search"]},
        headers={"cookie": f"fintrack_session={PRIVATE['cookie']}"},
        json={key: PRIVATE[key] for key in ["email", "password", "amount", "description"]},
    )
    return response.status_code


def test_each_request_writes_one_line_with_its_details(
    log: Callable[[], list[dict[str, Any]]],
) -> None:
    TestClient(app).get("/api/health")

    [line] = log()
    assert line["method"] == "GET"
    assert line["route"] == "/api/health"
    assert line["status"] == 200
    assert line["duration_ms"] >= 0
    assert len(line["request_number"]) == 32
    assert datetime.fromisoformat(line["time"]).tzinfo is not None


def test_the_route_is_logged_as_a_pattern(
    client: TestClient, log: Callable[[], list[dict[str, Any]]]
) -> None:
    client.get("/test/items/9876", params={"text": PRIVATE["search"]})

    [line] = log()
    assert line["route"] == "/test/items/{item_id}"
    assert "9876" not in json.dumps(line)
    assert PRIVATE["search"] not in json.dumps(line)


def test_the_documentation_is_logged_with_its_route(
    log: Callable[[], list[dict[str, Any]]],
) -> None:
    TestClient(app).get("/api/docs")

    [line] = log()
    assert line["route"] == "/api/docs"


def test_an_unknown_address_is_logged_without_it(
    client: TestClient, log: Callable[[], list[dict[str, Any]]]
) -> None:
    client.get(f"/api/search/{PRIVATE['search']}")

    [line] = log()
    assert line["route"] is None
    assert line["status"] == 404
    assert PRIVATE["search"] not in json.dumps(line)


@pytest.mark.parametrize(
    ("method", "path", "status"),
    [
        ("GET", "/api/no-such-thing", 404),
        ("POST", "/test/purchases", 422),
        ("POST", "/test/crash", 500),
    ],
)
def test_the_request_number_in_an_error_matches_its_log_line(
    client: TestClient,
    log: Callable[[], list[dict[str, Any]]],
    method: str,
    path: str,
    status: int,
) -> None:
    response = client.request(method, path, json={"email": "x"})

    [line] = log()
    assert response.status_code == line["status"] == status
    assert response.json()["request_number"] == line["request_number"]


def test_an_unexpected_error_logs_where_it_happened(
    client: TestClient, log: Callable[[], list[dict[str, Any]]]
) -> None:
    client.post("/test/crash", json={})

    [line] = log()
    assert line["error"]["type"] == "RuntimeError"
    assert any("crash" in frame for frame in line["error"]["frames"])


@pytest.mark.parametrize(
    ("method", "path", "status"),
    [
        ("POST", "/test/purchases", 422),
        ("POST", "/test/crash", 500),
        ("POST", "/test/no-such-thing", 404),
    ],
)
def test_private_values_never_reach_the_logs(
    client: TestClient,
    log: Callable[[], list[dict[str, Any]]],
    caplog: pytest.LogCaptureFixture,
    method: str,
    path: str,
    status: int,
) -> None:
    caplog.set_level(logging.DEBUG)

    assert send_private_values(client, method, path) == status

    # Our own log, and anything another library logged. The test client logs the address it
    # called, but that is the caller's log, not the API's.
    others = [record for record in caplog.records if not record.name.startswith("httpx")]
    everything = json.dumps(log()) + "".join(record.getMessage() for record in others)
    for name, value in PRIVATE.items():
        assert value not in everything, f"the {name} reached the logs"


def test_uvicorns_own_line_with_the_full_address_stays_off() -> None:
    configure_logging()
    # Uvicorn sets up its logging after it has imported the API, which must not undo this.
    logging.config.dictConfig(LOGGING_CONFIG)

    record = logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 1, "GET /api/x?text=private", None, None
    )
    assert not logging.getLogger("uvicorn.access").filter(record)

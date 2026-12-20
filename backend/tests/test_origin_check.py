"""Refusing changes that another website's page asked a logged-in User's browser to make."""

import re
from collections.abc import Iterator

import pytest
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient
from httpx2 import Response

from app.config import get_settings
from app.main import app
from tests.helpers import sign_up

ALLOWED = "http://localhost:8000"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@pytest.fixture
def allow_only_localhost() -> Iterator[None]:
    settings = get_settings().model_copy(update={"allowed_origins": [ALLOWED]})
    app.dependency_overrides[get_settings] = lambda: settings
    yield
    app.dependency_overrides.pop(get_settings, None)


pytestmark = pytest.mark.usefixtures("allow_only_localhost")


def test_a_change_from_an_allowed_origin_goes_ahead(client: TestClient) -> None:
    response = sign_up_from(client, ALLOWED)

    assert response.status_code == 201


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.example",
        "http://localhost:9999",  # same site, different program
        "https://localhost:8000",  # different scheme
        "http://localhost:8000.evil.example",  # starts with an allowed origin
        "http://localhost",
        "null",  # sent by sandboxed pages and some redirects
        "",
    ],
)
def test_a_change_from_any_other_origin_is_refused(client: TestClient, origin: str) -> None:
    response = sign_up_from(client, origin)

    assert response.status_code == 403
    body = response.json()
    assert body["code"] == "origin_not_allowed"
    assert set(body) == {"code", "message", "request_number"}


def test_a_refused_change_changes_nothing(client: TestClient) -> None:
    sign_up_from(client, "https://evil.example")

    assert sign_up_from(client, ALLOWED).status_code == 201


def test_a_change_without_an_origin_goes_ahead(client: TestClient) -> None:
    # Programs such as curl send no Origin, and have no victim's cookie to borrow.
    assert sign_up(client).status_code == 201


def test_reading_is_never_refused(client: TestClient) -> None:
    sign_up(client)

    response = client.get("/api/users/me", headers={"origin": "https://evil.example"})

    assert response.status_code == 200


def test_an_allowed_list_with_several_origins_accepts_each(client: TestClient) -> None:
    second = "https://fintrack.example"
    settings = get_settings().model_copy(update={"allowed_origins": [ALLOWED, second]})
    app.dependency_overrides[get_settings] = lambda: settings

    assert client.post("/api/auth/logout", headers={"origin": ALLOWED}).status_code == 204
    assert client.post("/api/auth/logout", headers={"origin": second}).status_code == 204


def unsafe_routes() -> list[tuple[str, str]]:
    """Every route of the real API that can change data, with its path parameters filled in."""
    routes = []
    for context in iter_route_contexts(app.routes):
        if context.path is None:
            continue
        for method in sorted((context.methods or set()) - SAFE_METHODS):
            routes.append((method, re.sub(r"\{[^}]+\}", "1", context.path)))
    return routes


def test_there_are_routes_that_change_data() -> None:
    assert ("POST", "/api/auth/register") in unsafe_routes()


@pytest.mark.parametrize(("method", "path"), unsafe_routes())
def test_every_route_that_changes_data_is_covered(
    client: TestClient, method: str, path: str
) -> None:
    response = client.request(method, path, headers={"origin": "https://evil.example"})

    assert response.status_code == 403


def sign_up_from(client: TestClient, origin: str) -> Response:
    return client.post(
        "/api/auth/register",
        headers={"origin": origin},
        json={
            "email": "ada@example.com",
            "password": "plum-orbit-ladder-seven",
            "base_currency": "AUD",
        },
    )

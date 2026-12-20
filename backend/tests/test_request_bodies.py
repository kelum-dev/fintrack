"""Rules for every request body. The routes come from the API's own description, so a route added
later is covered without changing this file."""

import re
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.helpers import add_account


def routes_with_a_body() -> list[tuple[str, str]]:
    return [
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method, operation in operations.items()
        if "requestBody" in operation
    ]


def test_there_are_routes_with_a_body() -> None:
    assert ("PATCH", "/api/accounts/{account_id}") in routes_with_a_body()


@pytest.mark.parametrize(("method", "path"), routes_with_a_body())
def test_an_unknown_field_is_refused_and_named(ada: TestClient, method: str, path: str) -> None:
    address = re.sub(r"\{[^}]+\}", "1", path)

    response = ada.request(method, address, json={"colour": "a-submitted-value"})

    assert response.status_code == 422
    assert "colour" in response.json()["fields"]
    assert "a-submitted-value" not in response.text


def test_a_change_with_an_unknown_field_changes_nothing(ada: TestClient) -> None:
    account: dict[str, Any] = add_account(ada, name="Everyday").json()
    address = f"/api/accounts/{account['id']}"

    response = ada.patch(address, json={"name": "Bills", "balance": "5.00"})

    assert response.status_code == 422
    assert ada.get(address).json() == account

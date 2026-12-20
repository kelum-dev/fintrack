"""Error replies. Routes that fail on purpose are added to a fresh copy of the API."""

import re
from decimal import Decimal
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.errors import ApiError
from tests.helpers import make_api

REQUEST_NUMBER = re.compile(r"[0-9a-f]{32}")


class SignUp(BaseModel):
    email: str = Field(pattern="@")
    password: str = Field(min_length=12)
    amount: Decimal = Field(decimal_places=2)
    description: str = Field(max_length=5)


INVALID_SIGN_UP = {
    "email": "ada-at-example.com",
    "password": "hunter2",
    "amount": "12.345",
    "description": "Coffee at the pharmacy",
}


@pytest.fixture(scope="module")
def client() -> TestClient:
    api = make_api()

    @api.post("/test/sign-up")
    def sign_up(body: SignUp) -> str:
        return "signed up"

    @api.get("/test/crash")
    def crash() -> str:
        raise RuntimeError("connection to db-internal.example:5432 failed for user fintrack")

    @api.get("/test/refuse")
    def refuse() -> str:
        raise ApiError(409, "email_taken", "That email is already registered.")

    @api.get("/test/http-exception")
    def http_exception() -> str:
        raise HTTPException(status_code=401, detail="Bad token abc.def.ghi")

    return TestClient(api, raise_server_exceptions=False)


def assert_error_shape(body: dict[str, Any], code: str) -> None:
    assert body["code"] == code
    assert isinstance(body["message"], str) and body["message"]
    assert REQUEST_NUMBER.fullmatch(body["request_number"])


def test_an_unknown_address_gets_the_error_shape(client: TestClient) -> None:
    response = client.get("/api/no-such-thing")

    assert response.status_code == 404
    body = response.json()
    assert set(body) == {"code", "message", "request_number"}
    assert_error_shape(body, "not_found")


def test_a_wrong_method_gets_the_error_shape_and_lists_the_allowed_ones(
    client: TestClient,
) -> None:
    response = client.delete("/test/refuse")

    assert response.status_code == 405
    assert_error_shape(response.json(), "method_not_allowed")
    assert response.headers["allow"] == "GET"


def test_invalid_input_names_every_field_to_fix(client: TestClient) -> None:
    response = client.post("/test/sign-up", json=INVALID_SIGN_UP)

    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"code", "message", "request_number", "fields"}
    assert_error_shape(body, "invalid_input")
    assert sorted(body["fields"]) == ["amount", "description", "email", "password"]


def test_invalid_input_never_repeats_what_was_sent(client: TestClient) -> None:
    response = client.post("/test/sign-up", json=INVALID_SIGN_UP)

    for value in INVALID_SIGN_UP.values():
        assert value not in response.text


def test_a_missing_field_is_named(client: TestClient) -> None:
    missing = {key: value for key, value in INVALID_SIGN_UP.items() if key != "password"}

    response = client.post("/test/sign-up", json=missing)

    assert response.status_code == 422
    assert "password" in response.json()["fields"]


def test_a_body_that_is_not_json_is_named_as_the_body(client: TestClient) -> None:
    response = client.post(
        "/test/sign-up",
        content='{"password": "hunter2",',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json()["fields"] == ["body"]
    assert "hunter2" not in response.text


def test_an_unexpected_error_gets_the_error_shape_without_its_details(
    client: TestClient,
) -> None:
    response = client.get("/test/crash")

    assert response.status_code == 500
    body = response.json()
    assert set(body) == {"code", "message", "request_number"}
    assert_error_shape(body, "internal_error")
    for detail in ["RuntimeError", "db-internal", "5432", "fintrack", "Traceback"]:
        assert detail not in response.text


def test_a_feature_can_refuse_with_its_own_code_and_message(client: TestClient) -> None:
    response = client.get("/test/refuse")

    assert response.status_code == 409
    body = response.json()
    assert_error_shape(body, "email_taken")
    assert body["message"] == "That email is already registered."


def test_an_http_exception_gets_the_error_shape_without_its_detail(client: TestClient) -> None:
    response = client.get("/test/http-exception")

    assert response.status_code == 401
    assert_error_shape(response.json(), "unauthorized")
    assert "abc.def.ghi" not in response.text


def test_each_request_gets_its_own_number(client: TestClient) -> None:
    first = client.get("/api/no-such-thing").json()["request_number"]
    second = client.get("/api/no-such-thing").json()["request_number"]

    assert first != second


def test_the_real_api_uses_the_error_shape() -> None:
    from app.main import app

    response = TestClient(app).get("/api/no-such-thing")

    assert response.status_code == 404
    assert_error_shape(response.json(), "not_found")

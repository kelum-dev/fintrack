"""Signing up, logging in and logging out, through the API against the real database."""

import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.main import app
from app.users.models import User
from tests.conftest import TEST_SIGNING_KEY
from tests.helpers import PASSWORD, log_in, sign_up

COOKIE = "fintrack_login"


def cookie_attributes(set_cookie: str) -> dict[str, str]:
    """Turn 'name=value; HttpOnly; Max-Age=43200' into lowercase names and their values."""
    parts = [part.strip() for part in set_cookie.split(";")]
    attributes = {}
    for part in parts[1:]:
        name, _, value = part.partition("=")
        attributes[name.lower()] = value
    return attributes


# Signing up


def test_signing_up_creates_the_user_and_logs_them_in(client: TestClient) -> None:
    response = sign_up(client, email="ada@example.com", base_currency="LKR")

    assert response.status_code == 201
    user = response.json()
    assert set(user) == {"id", "email", "base_currency"}
    assert user["email"] == "ada@example.com"
    assert user["base_currency"] == "LKR"
    assert client.get("/api/users/me").json() == user


def test_the_password_is_stored_only_as_an_argon2id_hash(
    client: TestClient, session: Session
) -> None:
    sign_up(client)

    [stored] = session.scalars(select(User.password_hash))
    assert stored.startswith("$argon2id$")
    assert PASSWORD not in stored


@pytest.mark.parametrize(
    ("password", "message"),
    [
        ("1qaz2wsx3edc", "This password is too common."),
        ("my-Ada.Lovelace-key", "The password can't contain the part of your email before @."),
    ],
)
def test_a_password_that_breaks_a_rule_is_refused_with_the_reason(
    client: TestClient, password: str, message: str
) -> None:
    response = sign_up(client, email="ada.lovelace@example.com", password=password)

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "invalid_input"
    assert body["message"] == message
    assert body["fields"] == ["password"]
    assert password not in response.text


@pytest.mark.parametrize("length", [11, 129])
def test_a_password_of_the_wrong_length_is_refused(client: TestClient, length: int) -> None:
    response = sign_up(client, password="x" * length)

    assert response.status_code == 422
    assert response.json()["fields"] == ["password"]


@pytest.mark.parametrize(
    ("field", "value"),
    [("email", "not-an-email"), ("base_currency", "JPY"), ("base_currency", "aud")],
)
def test_invalid_details_are_refused(client: TestClient, field: str, value: str) -> None:
    response = sign_up(client, **{field: value})

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


@pytest.mark.parametrize(
    "currency",
    [
        "AUD",
        "CAD",
        "CHF",
        "DKK",
        "EUR",
        "GBP",
        "HKD",
        "INR",
        "LKR",
        "NOK",
        "NZD",
        "SEK",
        "SGD",
        "USD",
    ],
)
def test_every_listed_currency_is_accepted(client: TestClient, currency: str) -> None:
    assert sign_up(client, base_currency=currency).status_code == 201


def test_a_taken_email_is_refused_whatever_its_case(
    make_client: Callable[[], TestClient],
) -> None:
    assert sign_up(make_client(), email="ada@example.com").status_code == 201

    response = sign_up(make_client(), email="ADA@Example.com")

    assert response.status_code == 409
    assert response.json()["code"] == "email_taken"


def test_sign_up_can_be_turned_off_while_login_still_works(client: TestClient) -> None:
    sign_up(client)
    settings = get_settings().model_copy(update={"sign_up_enabled": False})
    app.dependency_overrides[get_settings] = lambda: settings

    response = sign_up(client, email="ben@example.com")

    assert response.status_code == 403
    assert response.json()["code"] == "sign_up_closed"
    assert log_in(client).status_code == 200


# Logging in


def test_logging_in_sets_a_protected_cookie_for_12_hours(client: TestClient) -> None:
    sign_up(client)
    client.cookies.clear()

    response = log_in(client)

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"
    attributes = cookie_attributes(response.headers["set-cookie"])
    assert "httponly" in attributes
    assert "secure" in attributes
    assert attributes["samesite"].lower() == "lax"
    assert attributes["max-age"] == "43200"
    assert attributes["path"] == "/"


def test_the_login_token_holds_only_the_user_and_the_expiry_time(client: TestClient) -> None:
    user_id = sign_up(client).json()["id"]

    contents = jwt.decode(client.cookies[COOKIE], TEST_SIGNING_KEY, algorithms=["HS256"])

    assert set(contents) == {"sub", "exp"}
    assert contents["sub"] == str(user_id)
    expires = datetime.fromtimestamp(contents["exp"], UTC)
    assert abs(expires - (datetime.now(UTC) + timedelta(hours=12))) < timedelta(minutes=1)


def test_logging_in_ignores_the_case_of_the_email(client: TestClient) -> None:
    sign_up(client, email="ada@example.com")

    assert log_in(client, email="Ada@EXAMPLE.com").status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("ada@example.com", "the-wrong-password"),
        ("nobody@example.com", PASSWORD),
        ("ada\0@example.com", PASSWORD),  # PostgreSQL can't hold a null character
        ("ada@example.com", "a\0b"),
    ],
)
def test_a_failed_login_never_says_which_part_was_wrong(
    client: TestClient, email: str, password: str
) -> None:
    sign_up(client)
    client.cookies.clear()

    response = log_in(client, email=email, password=password)

    assert response.status_code == 401
    assert response.json()["code"] == "login_failed"
    assert response.json()["message"] == "Incorrect email or password."
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("email", ["ada@example.com", "nobody@example.com", "ada\0@example.com"])
def test_a_failed_login_checks_one_hash_whether_or_not_the_email_exists(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, email: str
) -> None:
    sign_up(client)
    checks = []
    real_verify = PasswordHasher.verify

    def counting_verify(self: PasswordHasher, password_hash: str, password: str) -> bool:
        checks.append(password_hash)
        return real_verify(self, password_hash, password)

    monkeypatch.setattr(PasswordHasher, "verify", counting_verify)

    log_in(client, email=email, password="the-wrong-password")

    assert len(checks) == 1


# Logging out, and routes that need a login


def test_logging_out_removes_the_cookie(client: TestClient) -> None:
    sign_up(client)

    response = client.post("/api/auth/logout")

    assert response.status_code == 204
    assert COOKIE not in client.cookies
    assert client.get("/api/users/me").status_code == 401


def test_logging_out_without_a_login_still_succeeds(client: TestClient) -> None:
    assert client.post("/api/auth/logout").status_code == 204


def test_a_protected_route_without_a_login_is_refused(client: TestClient) -> None:
    response = client.get("/api/users/me")

    assert response.status_code == 401
    assert response.json()["code"] == "not_logged_in"


def forged_token(user_id: int, expires: datetime, key: str = TEST_SIGNING_KEY) -> str:
    return jwt.encode({"sub": str(user_id), "exp": expires}, key, algorithm="HS256")


@pytest.mark.parametrize(
    "make_token",
    [
        pytest.param(
            lambda user_id: forged_token(user_id, datetime.now(UTC) - timedelta(seconds=1)),
            id="expired",
        ),
        pytest.param(
            lambda user_id: forged_token(
                user_id, datetime.now(UTC) + timedelta(hours=1), key="x" * 40
            ),
            id="signed with another key",
        ),
        pytest.param(
            lambda user_id: forged_token(user_id + 1000, datetime.now(UTC) + timedelta(hours=1)),
            id="for a user who doesn't exist",
        ),
        pytest.param(lambda user_id: "not-a-token", id="rubbish"),
    ],
)
def test_a_protected_route_with_a_bad_token_is_refused(
    client: TestClient, make_token: Callable[[int], str]
) -> None:
    user_id = sign_up(client).json()["id"]
    client.cookies.clear()
    client.cookies.set(COOKIE, make_token(user_id))

    response = client.get("/api/users/me")

    assert response.status_code == 401
    assert response.json()["code"] == "not_logged_in"


# Showing the logged-in User


def test_each_user_sees_only_their_own_details(make_client: Callable[[], TestClient]) -> None:
    ada, ben = make_client(), make_client()
    sign_up(ada, email="ada@example.com", base_currency="AUD")
    sign_up(ben, email="ben@example.com", base_currency="GBP")

    assert ada.get("/api/users/me").json()["email"] == "ada@example.com"
    assert ben.get("/api/users/me").json()["base_currency"] == "GBP"


# Logs


def test_log_lines_name_the_logged_in_user(
    client: TestClient, log: Callable[[], list[dict[str, Any]]]
) -> None:
    client.get("/api/users/me")
    user_id = sign_up(client).json()["id"]
    client.get("/api/users/me")

    refused, signed_up, shown = log()
    assert refused["user_id"] is None
    assert signed_up["user_id"] == user_id
    assert shown["user_id"] == user_id


def test_signing_up_and_logging_in_log_no_private_values(
    client: TestClient, log: Callable[[], list[dict[str, Any]]]
) -> None:
    sign_up(client, email="ada@example.com")
    log_in(client, email="ada@example.com")
    log_in(client, email="ada@example.com", password="the-wrong-password")

    everything = json.dumps(log())
    for value in ["ada@example.com", PASSWORD, "the-wrong-password", client.cookies[COOKIE]]:
        assert value not in everything

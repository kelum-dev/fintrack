"""The signed login token, tested directly because it is pure logic."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.auth.tokens import TOKEN_LIFETIME, create_token, read_token

KEY = "a-signing-key-of-at-least-32-characters"


def test_a_token_names_its_user() -> None:
    token = create_token(42, KEY, datetime.now(UTC))

    assert read_token(token, KEY) == 42


def test_a_token_holds_only_the_user_and_the_expiry_time() -> None:
    now = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)

    contents = jwt.decode(create_token(42, KEY, now), options={"verify_signature": False})

    assert contents == {"sub": "42", "exp": int((now + timedelta(hours=12)).timestamp())}
    assert TOKEN_LIFETIME == timedelta(hours=12)


def test_an_expired_token_is_refused() -> None:
    token = create_token(42, KEY, datetime.now(UTC) - TOKEN_LIFETIME - timedelta(seconds=1))

    assert read_token(token, KEY) is None


def test_a_token_signed_with_another_key_is_refused() -> None:
    token = create_token(42, "another-key-of-at-least-32-characters!", datetime.now(UTC))

    assert read_token(token, KEY) is None


def test_an_altered_token_is_refused() -> None:
    header, _, signature = create_token(42, KEY, datetime.now(UTC)).split(".")
    future = int((datetime.now(UTC) + TOKEN_LIFETIME).timestamp())
    forged_contents = jwt.utils.base64url_encode(f'{{"sub":"1","exp":{future}}}'.encode())

    assert read_token(f"{header}.{forged_contents.decode()}.{signature}", KEY) is None


@pytest.mark.parametrize(
    "contents",
    [
        {"sub": "42"},  # never expires
        {"exp": 9999999999},  # names nobody
        {"sub": "forty-two", "exp": 9999999999},
    ],
)
def test_a_token_without_proper_contents_is_refused(contents: dict[str, object]) -> None:
    assert read_token(jwt.encode(contents, KEY, algorithm="HS256"), KEY) is None


def test_an_unsigned_token_is_refused() -> None:
    token = jwt.encode({"sub": "42", "exp": 9999999999}, key=None, algorithm="none")

    assert read_token(token, KEY) is None


@pytest.mark.parametrize("token", ["", "not-a-token", "a.b.c"])
def test_rubbish_is_refused(token: str) -> None:
    assert read_token(token, KEY) is None

"""The password rules and hashing, tested directly because they are pure logic."""

import pytest

from app.auth.passwords import check_login, hash_password, password_problem

EMAIL = "ada.lovelace@example.com"


@pytest.mark.parametrize(
    "password",
    [
        "plum-orbit-ladder-seven",
        "kq7-vexa-ruw",  # exactly the shortest allowed
        "é" * 128,  # the longest allowed, counted in characters, not bytes
    ],
)
def test_an_acceptable_password_has_no_problem(password: str) -> None:
    assert password_problem(password, EMAIL) is None


@pytest.mark.parametrize(
    ("password", "problem"),
    [
        ("x" * 11, "Use at least 12 characters."),
        ("x" * 129, "Use at most 128 characters."),
        ("1qaz2wsx3edc", "This password is too common."),
        ("1QAZ2WSX3EDC", "This password is too common."),
        ("my-Ada.Lovelace-password", "The password can't contain the part of your email before @."),
    ],
)
def test_a_password_that_breaks_a_rule_is_refused_with_the_reason(
    password: str, problem: str
) -> None:
    assert password_problem(password, EMAIL) == problem


def test_a_short_email_name_may_appear_in_the_password() -> None:
    # Names under 4 characters would rule out too many passwords by chance.
    assert password_problem("my-bob-password-here", "bob@example.com") is None


def test_a_password_is_stored_as_an_argon2id_hash() -> None:
    password_hash = hash_password("plum-orbit-ladder-seven")

    assert password_hash.startswith("$argon2id$")
    assert "plum-orbit-ladder-seven" not in password_hash


def test_the_same_password_gets_a_different_hash_each_time() -> None:
    assert hash_password("plum-orbit-ladder-seven") != hash_password("plum-orbit-ladder-seven")


def test_a_login_matches_only_the_right_password() -> None:
    password_hash = hash_password("plum-orbit-ladder-seven")

    assert check_login("plum-orbit-ladder-seven", password_hash)
    assert not check_login("plum-orbit-ladder-eight", password_hash)


def test_a_login_without_a_stored_hash_fails() -> None:
    assert not check_login("plum-orbit-ladder-seven", None)

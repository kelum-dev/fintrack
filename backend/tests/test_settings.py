"""Starts the API as a separate process, the way a person would meet these errors."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).parents[1]

VALID = {
    "POSTGRES_HOST": "localhost",
    "POSTGRES_PORT": "5432",
    "POSTGRES_DB": "fintrack",
    "POSTGRES_USER": "fintrack",
    "POSTGRES_PASSWORD": "do-not-show-this",
    "TOKEN_SIGNING_KEY": "a-signing-key-of-at-least-32-characters",
}


def start_api(settings: dict[str, str]) -> subprocess.CompletedProcess[str]:
    other_variables = {name: value for name, value in os.environ.items() if name not in VALID}
    return subprocess.run(
        [sys.executable, "-c", "import app.main"],
        cwd=BACKEND,
        env=other_variables | settings,
        capture_output=True,
        text=True,
        check=False,
    )


def test_api_starts_with_every_setting_present() -> None:
    result = start_api(VALID)

    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("name", VALID)
def test_api_refuses_to_start_and_names_a_missing_setting(name: str) -> None:
    result = start_api({key: value for key, value in VALID.items() if key != name})

    assert result.returncode != 0
    assert name in result.stderr


def test_an_empty_setting_counts_as_missing() -> None:
    result = start_api(VALID | {"POSTGRES_PASSWORD": ""})

    assert result.returncode != 0
    assert "POSTGRES_PASSWORD" in result.stderr


def test_a_settings_error_does_not_show_the_password() -> None:
    result = start_api(VALID | {"POSTGRES_PORT": "not-a-number"})

    assert result.returncode != 0
    assert "POSTGRES_PORT" in result.stderr
    assert "do-not-show-this" not in result.stdout + result.stderr


def test_api_refuses_to_start_with_a_short_signing_key() -> None:
    short_key = "only-31-characters-long-abcdefg"
    result = start_api(VALID | {"TOKEN_SIGNING_KEY": short_key})

    assert result.returncode != 0
    assert "TOKEN_SIGNING_KEY" in result.stderr
    assert short_key not in result.stdout + result.stderr


@pytest.mark.parametrize(
    "origins",
    ["http://localhost:8000/", "localhost:8000", "http://localhost:8000/api", "ftp://example.com"],
)
def test_api_refuses_to_start_with_an_allowed_origin_that_is_not_an_origin(origins: str) -> None:
    result = start_api(VALID | {"ALLOWED_ORIGINS": origins})

    assert result.returncode != 0
    assert "ALLOWED_ORIGINS" in result.stderr


def test_allowed_origins_are_read_as_a_comma_separated_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.config import Settings

    monkeypatch.setenv("ALLOWED_ORIGINS", "http://localhost:8000, https://FinTrack.example")

    assert Settings().allowed_origins == ["http://localhost:8000", "https://fintrack.example"]


def test_allowed_origins_default_to_the_local_address(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import Settings

    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)

    assert Settings().allowed_origins == ["http://localhost:8000"]

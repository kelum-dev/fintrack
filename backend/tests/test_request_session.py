"""No real route saves data yet, so these tests use a small API with the real session code."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database import SessionDep, get_session_factory
from app.users.models import User


def make_user(email: str) -> User:
    return User(email=email, password_hash="not-a-real-hash", base_currency="USD")


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    api = FastAPI()
    api.dependency_overrides[get_session_factory] = lambda: session_factory

    @api.post("/save")
    def save(email: str, session: SessionDep) -> str:
        session.add(make_user(email))
        return "saved"

    @api.post("/save-then-crash")
    def save_then_crash(email: str, session: SessionDep) -> str:
        session.add(make_user(email))
        session.flush()
        raise RuntimeError("something broke after the first change")

    @api.post("/save-then-refuse")
    def save_then_refuse(email: str, session: SessionDep) -> str:
        session.add(make_user(email))
        session.flush()
        raise HTTPException(status_code=409)

    with TestClient(api, raise_server_exceptions=False) as client:
        yield client


def saved_emails(session: Session) -> list[str]:
    return list(session.scalars(select(User.email)))


def test_a_successful_request_saves_its_changes(client: TestClient, session: Session) -> None:
    response = client.post("/save", params={"email": "ada@example.com"})

    assert response.status_code == 200
    assert saved_emails(session) == ["ada@example.com"]


@pytest.mark.parametrize(
    ("path", "status"), [("/save-then-crash", 500), ("/save-then-refuse", 409)]
)
def test_a_failed_request_saves_nothing(
    client: TestClient, session: Session, path: str, status: int
) -> None:
    response = client.post(path, params={"email": "ada@example.com"})

    assert response.status_code == status
    assert saved_emails(session) == []


def test_a_request_whose_changes_cannot_be_saved_does_not_report_success(
    client: TestClient,
) -> None:
    client.post("/save", params={"email": "ada@example.com"})

    # The database only finds the duplicate when the session saves, after the route has returned.
    response = client.post("/save", params={"email": "ADA@example.com"})

    assert response.status_code == 500

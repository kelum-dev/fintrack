import io
import json
import logging
import os
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from psycopg import sql
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

# Set before any test imports the API, so every test uses this database and never the real one.
TEST_DATABASE = "fintrack_test"
os.environ["POSTGRES_DB"] = TEST_DATABASE
TEST_SIGNING_KEY = "a-signing-key-used-only-by-the-tests"
os.environ["TOKEN_SIGNING_KEY"] = TEST_SIGNING_KEY


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(toml_file=Path(__file__).parents[1] / "pyproject.toml")


@pytest.fixture(scope="session", autouse=True)
def test_database(alembic_config: Config) -> None:
    """Build a new test database from the real migrations, once per test run."""
    from app.config import get_settings

    settings = get_settings()
    # A database can't be created from inside itself, so this connects to the built-in one.
    with psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname="postgres",
        user=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        connect_timeout=5,
        autocommit=True,
    ) as connection:
        name = sql.Identifier(TEST_DATABASE)
        connection.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
        connection.execute(sql.SQL("CREATE DATABASE {}").format(name))
    command.upgrade(alembic_config, "head")


@pytest.fixture
def session_factory() -> Iterator[sessionmaker[Session]]:
    """Make sessions whose changes disappear after the test, even the ones they commit.

    Everything happens inside one outer transaction that is never committed. A commit in a test
    only completes a savepoint within it.
    """
    from app.database import get_engine

    with get_engine().connect() as connection:
        transaction = connection.begin()
        yield sessionmaker(connection, join_transaction_mode="create_savepoint")
        transaction.rollback()


@pytest.fixture
def session(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    with session_factory() as session:
        yield session


@pytest.fixture
def make_client(session_factory: sessionmaker[Session]) -> Iterator[Callable[[], TestClient]]:
    """Make clients of the real API, each with its own cookies, so each can be a different User.

    The address uses https, because the client would otherwise not send back a Secure cookie.
    """
    from app.database import get_session_factory
    from app.main import app

    app.dependency_overrides[get_session_factory] = lambda: session_factory
    yield lambda: TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()


@pytest.fixture
def client(make_client: Callable[[], TestClient]) -> TestClient:
    return make_client()


@pytest.fixture
def log() -> Iterator[Callable[[], list[dict[str, Any]]]]:
    """Copy what the API logs into memory, formatted exactly as it is for the real output."""
    from app.request_log import json_handler

    stream = io.StringIO()
    handler = json_handler(stream)
    logger = logging.getLogger("app")
    logger.addHandler(handler)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    logger.removeHandler(handler)


@pytest.fixture
def ada(make_client: Callable[[], TestClient]) -> TestClient:
    from tests.helpers import sign_up

    client = make_client()
    sign_up(client, email="ada@example.com")
    return client


@pytest.fixture
def ben(make_client: Callable[[], TestClient]) -> TestClient:
    from tests.helpers import sign_up

    client = make_client()
    sign_up(client, email="ben@example.com")
    return client


@pytest.fixture
def committed_user() -> Iterator[int]:
    """A User who is really saved, for tests that need two separate database connections.

    Everything they own is deleted afterwards, because no outer transaction undoes it.
    """
    from app.accounts.models import Account
    from app.categories.models import Category
    from app.database import get_session_factory
    from app.transactions.models import Transaction
    from app.transfers.models import Transfer
    from app.users.models import User

    factory = get_session_factory()
    with factory.begin() as session:
        user = User(
            email=f"race-{uuid.uuid4().hex}@example.com",
            password_hash="not-a-real-hash",
            base_currency="AUD",
        )
        session.add(user)
        session.flush()
        user_id = user.id
    yield user_id
    with factory.begin() as session:
        accounts = select(Account.id).where(Account.user_id == user_id)
        own_transactions = Transaction.account_id.in_(accounts)
        transfers = select(Transaction.transfer_id).where(own_transactions)
        session.execute(delete(Transfer).where(Transfer.id.in_(transfers)))
        session.execute(delete(Transaction).where(own_transactions))
        session.execute(delete(Account).where(Account.user_id == user_id))
        own = delete(Category).where(Category.user_id == user_id)
        session.execute(own.where(Category.parent_id.is_not(None)))
        session.execute(own)
        session.execute(delete(User).where(User.id == user_id))

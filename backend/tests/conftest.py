import os
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy.orm import Session, sessionmaker

# Set before any test imports the API, so every test uses this database and never the real one.
TEST_DATABASE = "fintrack_test"
os.environ["POSTGRES_DB"] = TEST_DATABASE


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

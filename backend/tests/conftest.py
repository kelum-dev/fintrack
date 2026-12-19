import os

import psycopg
import pytest
from psycopg import sql

# Set before any test imports the API, so every test uses this database and never the real one.
TEST_DATABASE = "fintrack_test"
os.environ["POSTGRES_DB"] = TEST_DATABASE


@pytest.fixture(scope="session", autouse=True)
def test_database() -> None:
    """Create the test database if this is the first run."""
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
        found = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", [TEST_DATABASE]
        ).fetchone()
        if found is None:
            connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DATABASE)))

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.database import get_engine


def test_models_and_migrations_describe_the_same_structure(alembic_config: Config) -> None:
    # Raises an error that lists the differences, if there are any.
    command.check(alembic_config)


def test_every_migration_can_be_undone_and_applied_again(alembic_config: Config) -> None:
    command.downgrade(alembic_config, "base")
    assert inspect(get_engine()).get_table_names() == ["alembic_version"]

    command.upgrade(alembic_config, "head")
    assert "users" in inspect(get_engine()).get_table_names()

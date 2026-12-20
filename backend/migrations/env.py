"""Alembic runs this file for every migration command."""

import logging

from alembic import context

# Import every feature's models here, so Alembic knows about their tables.
import app.accounts.models  # noqa: F401
import app.categories.models  # noqa: F401
import app.transactions.models  # noqa: F401
import app.transfers.models  # noqa: F401
import app.users.models  # noqa: F401
from app.database import Base, get_engine

# Shows each migration as it is applied.
logging.basicConfig(level=logging.INFO, format="%(message)s")

with get_engine().connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()

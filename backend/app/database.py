import logging
from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

import psycopg
from fastapi import Depends
from sqlalchemy import URL, Engine, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT_SECONDS = 2


class Base(DeclarativeBase):
    """The parent of every model. It knows the structure of all tables."""

    # Predictable names let a later migration change or remove a constraint.
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )


@lru_cache
def get_engine() -> Engine:
    """Create the pool of database connections that all requests share."""
    settings = get_settings()
    url = URL.create(
        "postgresql+psycopg",
        username=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
    )
    return create_engine(
        url,
        # Replaces a connection that broke while idle, for example when the database restarted.
        pool_pre_ping=True,
        # Keeps saved values, such as password hashes, out of error messages.
        hide_parameters=True,
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(get_engine())


def get_session(
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Iterator[Session]:
    """Give one request one session. Save its changes if it succeeds, or undo them all."""
    with factory.begin() as session:
        yield session


# scope="function" saves before the reply is sent. By default FastAPI would save afterwards, and the
# user could be told "done" about a change that then failed.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]


def can_connect(settings: Settings) -> bool:
    """Open and close a new connection, giving up quickly if the database doesn't answer."""
    try:
        with psycopg.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            dbname=settings.postgres_db,
            user=settings.postgres_user,
            password=settings.postgres_password.get_secret_value(),
            connect_timeout=CONNECT_TIMEOUT_SECONDS,
        ):
            return True
    except psycopg.OperationalError as error:
        # The reason goes to the log only, because it can include the address and user name.
        logger.warning("Can't connect to the database: %s", error)
        return False

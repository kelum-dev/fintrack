import logging

import psycopg

from app.config import Settings

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT_SECONDS = 2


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

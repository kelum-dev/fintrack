import socket
import time
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

client = TestClient(app)


@pytest.fixture
def silent_server() -> Iterator[int]:
    """Accepts connections but never answers, like a database that has frozen."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        yield server.getsockname()[1]


@pytest.fixture
def closed_port() -> int:
    """A port with nothing listening, like a database that has stopped."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        port: int = server.getsockname()[1]
    return port


@pytest.fixture
def use_database_port() -> Iterator[Callable[[int], None]]:
    def use(port: int) -> None:
        settings = get_settings().model_copy(
            update={"postgres_host": "127.0.0.1", "postgres_port": port}
        )
        app.dependency_overrides[get_settings] = lambda: settings

    yield use
    app.dependency_overrides.clear()


def test_ready_when_the_database_can_be_reached() -> None:
    response = client.get("/api/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_not_ready_when_the_database_is_down(
    use_database_port: Callable[[int], None], closed_port: int
) -> None:
    use_database_port(closed_port)

    response = client.get("/api/health/ready")

    assert response.status_code == 503
    # The whole reply is compared, so no connection detail can slip in.
    assert response.json() == {"status": "unavailable"}
    assert client.get("/api/health").status_code == 200


def test_not_ready_within_seconds_when_the_database_is_frozen(
    use_database_port: Callable[[int], None], silent_server: int
) -> None:
    use_database_port(silent_server)

    started = time.monotonic()
    response = client.get("/api/health/ready")

    assert response.status_code == 503
    assert time.monotonic() - started < 5

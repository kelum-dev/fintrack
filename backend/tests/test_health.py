from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_succeeds_while_the_api_is_running() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "broken on purpose"}

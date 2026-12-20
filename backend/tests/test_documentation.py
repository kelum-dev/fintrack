import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_interactive_documentation_is_served_under_api() -> None:
    response = client.get("/api/docs")

    assert response.status_code == 200
    assert "/api/openapi.json" in response.text


def test_api_description_lists_the_health_check() -> None:
    response = client.get("/api/openapi.json")

    assert response.status_code == 200
    assert "/api/health" in response.json()["paths"]


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_documentation_is_not_served_outside_api(path: str) -> None:
    assert client.get(path).status_code == 404


def test_every_route_starts_with_api() -> None:
    paths = client.get("/api/openapi.json").json()["paths"]

    assert [path for path in paths if not path.startswith("/api/")] == []


def test_every_invalid_input_error_is_described_in_the_shape_the_api_sends() -> None:
    description = client.get("/api/openapi.json").json()

    shapes = [
        operation["responses"]["422"]["content"]["application/json"]["schema"]["$ref"]
        for operations in description["paths"].values()
        for operation in operations.values()
        if "422" in operation["responses"]
    ]

    assert set(shapes) == {"#/components/schemas/ErrorReply"}
    assert "HTTPValidationError" not in description["components"]["schemas"]

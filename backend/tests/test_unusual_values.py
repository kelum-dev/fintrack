"""Values that are valid JSON but that PostgreSQL can't hold. They must be refused, not crash."""

import pytest
from fastapi.testclient import TestClient

from tests.helpers import add_account, add_category

TOO_BIG = 2**63  # one more than the largest id the database can hold


@pytest.mark.parametrize("feature", ["accounts", "categories"])
@pytest.mark.parametrize(("method", "body"), [("PATCH", {"name": "Mine now"}), ("DELETE", None)])
def test_an_id_too_big_for_the_database_is_refused(
    ada: TestClient, feature: str, method: str, body: dict[str, str] | None
) -> None:
    response = ada.request(method, f"/api/{feature}/{TOO_BIG}", json=body)

    assert response.status_code == 422


def test_a_parent_id_too_big_for_the_database_is_refused(ada: TestClient) -> None:
    response = add_category(ada, "Hobbies", parent_id=TOO_BIG)

    assert response.status_code == 422
    assert response.json()["fields"] == ["parent_id"]


def test_a_name_with_a_null_character_is_refused(ada: TestClient) -> None:
    for response in [add_account(ada, name="a\0b"), add_category(ada, "a\0b")]:
        assert response.status_code == 422
        assert response.json()["fields"] == ["name"]

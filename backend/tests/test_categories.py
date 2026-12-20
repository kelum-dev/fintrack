"""Organizing Categories, through the API against the real database."""

import threading
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.categories import service
from app.database import get_session_factory
from tests.helpers import add_category, category_id

SYSTEM_CATEGORIES = {
    ("Housing", None, "spending"),
    ("Utilities", None, "spending"),
    ("Food", None, "spending"),
    ("Groceries", "Food", "spending"),
    ("Eating out", "Food", "spending"),
    ("Transport", None, "spending"),
    ("Health", None, "spending"),
    ("Shopping", None, "spending"),
    ("Entertainment", None, "spending"),
    ("Travel", None, "spending"),
    ("Education", None, "spending"),
    ("Fees", None, "spending"),
    ("Other spending", None, "spending"),
    ("Salary", None, "income"),
    ("Interest", None, "income"),
    ("Other income", None, "income"),
}


def own_categories(client: TestClient) -> list[dict[str, Any]]:
    return [item for item in client.get("/api/categories").json() if not item["system"]]


# Listing


def test_every_user_sees_the_system_categories(ada: TestClient, ben: TestClient) -> None:
    for client in [ada, ben]:
        categories = client.get("/api/categories").json()
        names = {category["id"]: category["name"] for category in categories}

        assert all(category["system"] for category in categories)
        assert {
            (item["name"], names.get(item["parent_id"]), item["kind"]) for item in categories
        } == SYSTEM_CATEGORIES


def test_each_category_is_listed_before_its_children(ada: TestClient) -> None:
    add_category(ada, "Bakery", parent_id=category_id(ada, "Food"))

    names = [category["name"] for category in ada.get("/api/categories").json()]

    start = names.index("Food")
    assert names[start : start + 4] == ["Food", "Bakery", "Eating out", "Groceries"]


# Adding


@pytest.mark.parametrize("kind", ["spending", "income"])
def test_a_top_level_category_can_be_added(ada: TestClient, kind: str) -> None:
    response = add_category(ada, "  Side jobs  ", kind=kind)

    assert response.status_code == 201
    category = response.json()
    assert category == {
        "id": category["id"],
        "name": "Side jobs",
        "kind": kind,
        "parent_id": None,
        "system": False,
    }
    assert own_categories(ada) == [category]


@pytest.mark.parametrize(("parent", "kind"), [("Food", "spending"), ("Salary", "income")])
def test_a_child_of_a_system_category_follows_its_kind(
    ada: TestClient, parent: str, kind: str
) -> None:
    parent_id = category_id(ada, parent)

    response = add_category(ada, "Extra", parent_id=parent_id)

    assert response.status_code == 201
    assert response.json()["parent_id"] == parent_id
    assert response.json()["kind"] == kind


def test_a_child_can_be_added_under_the_users_own_category(ada: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]

    assert add_category(ada, "Chess", parent_id=hobbies).json()["parent_id"] == hobbies


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"name": "", "kind": "spending"}, "name"),
        ({"name": "x" * 101, "kind": "spending"}, "name"),
        ({"name": "Hobbies", "kind": "transfer"}, "kind"),
        ({"name": "Hobbies"}, "kind"),  # a top-level Category needs one
        ({"name": "Hobbies", "parent_id": 1, "kind": "spending"}, "kind"),  # a child follows
    ],
)
def test_invalid_details_are_refused_and_named(
    ada: TestClient, body: dict[str, object], field: str
) -> None:
    response = ada.post("/api/categories", json=body)

    assert response.status_code == 422
    assert response.json()["fields"] == [field]


def test_a_child_cannot_have_children(ada: TestClient) -> None:
    response = add_category(ada, "Organic", parent_id=category_id(ada, "Groceries"))

    assert response.status_code == 422
    assert response.json()["code"] == "category_too_deep"
    assert response.json()["fields"] == ["parent_id"]


# Names


def test_a_name_in_use_under_the_same_parent_is_refused_ignoring_case(ada: TestClient) -> None:
    food = category_id(ada, "Food")
    add_category(ada, "Hobbies")
    add_category(ada, "Coffee", parent_id=food)

    for response in [
        add_category(ada, "HOBBIES"),  # the User's own, at the top level
        add_category(ada, "HOBBIES", kind="income"),  # the kind makes no difference
        add_category(ada, "travel"),  # a system one, at the top level
        add_category(ada, "coffee", parent_id=food),  # the User's own, under a parent
        add_category(ada, "groceries", parent_id=food),  # a system one, under a parent
    ]:
        assert response.status_code == 409
        assert response.json()["code"] == "category_name_taken"


def test_the_same_name_can_be_used_under_different_parents(ada: TestClient) -> None:
    add_category(ada, "Gifts")

    assert add_category(ada, "Gifts", parent_id=category_id(ada, "Shopping")).status_code == 201


def test_two_users_can_use_the_same_name(ada: TestClient, ben: TestClient) -> None:
    food = category_id(ada, "Food")

    assert add_category(ada, "Coffee", parent_id=food).status_code == 201
    assert add_category(ben, "Coffee", parent_id=food).status_code == 201


# Renaming and moving


def test_a_category_can_be_renamed(ada: TestClient) -> None:
    category = add_category(ada, "Hobbies").json()

    response = ada.patch(f"/api/categories/{category['id']}", json={"name": "HOBBIES"})

    assert response.status_code == 200
    assert response.json() == category | {"name": "HOBBIES"}
    assert own_categories(ada) == [response.json()]


def test_renaming_to_a_name_in_use_is_refused(ada: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]

    response = ada.patch(f"/api/categories/{hobbies}", json={"name": "Travel"})

    assert response.status_code == 409
    assert own_categories(ada)[0]["name"] == "Hobbies"


def test_a_name_cannot_be_removed(ada: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]

    response = ada.patch(f"/api/categories/{hobbies}", json={"name": None})

    assert response.status_code == 422
    assert response.json()["fields"] == ["name"]


def test_a_moved_category_follows_its_new_parent(ada: TestClient) -> None:
    bonus = add_category(ada, "Bonus", kind="spending").json()["id"]
    salary = category_id(ada, "Salary")

    response = ada.patch(f"/api/categories/{bonus}", json={"parent_id": salary})

    assert response.status_code == 200
    assert response.json()["parent_id"] == salary
    assert response.json()["kind"] == "income"
    assert response.json()["name"] == "Bonus"


def test_a_child_moved_to_the_top_level_keeps_its_kind(ada: TestClient) -> None:
    bonus = add_category(ada, "Bonus", parent_id=category_id(ada, "Salary")).json()["id"]

    response = ada.patch(f"/api/categories/{bonus}", json={"parent_id": None})

    assert response.json()["parent_id"] is None
    assert response.json()["kind"] == "income"


def test_moving_to_where_the_name_is_in_use_is_refused(ada: TestClient) -> None:
    groceries = add_category(ada, "Groceries").json()["id"]

    response = ada.patch(
        f"/api/categories/{groceries}", json={"parent_id": category_id(ada, "Food")}
    )

    assert response.status_code == 409
    assert response.json()["code"] == "category_name_taken"


def test_a_category_cannot_move_under_a_child_or_itself(ada: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]

    for parent_id in [category_id(ada, "Groceries"), hobbies]:
        response = ada.patch(f"/api/categories/{hobbies}", json={"parent_id": parent_id})

        assert response.status_code == 422
        assert response.json()["code"] == "category_too_deep"


def test_a_category_with_children_cannot_move_under_another(ada: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]
    add_category(ada, "Chess", parent_id=hobbies)

    response = ada.patch(
        f"/api/categories/{hobbies}", json={"parent_id": category_id(ada, "Entertainment")}
    )

    assert response.status_code == 409
    assert response.json()["code"] == "category_has_children"


# Deleting


def test_a_category_can_be_deleted(ada: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]

    assert ada.delete(f"/api/categories/{hobbies}").status_code == 204
    assert own_categories(ada) == []


def test_a_category_with_children_cannot_be_deleted(ada: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]
    chess = add_category(ada, "Chess", parent_id=hobbies).json()["id"]

    response = ada.delete(f"/api/categories/{hobbies}")

    assert response.status_code == 409
    assert response.json()["code"] == "category_has_children"
    # Once the child is gone, the parent can go too.
    assert ada.delete(f"/api/categories/{chess}").status_code == 204
    assert ada.delete(f"/api/categories/{hobbies}").status_code == 204


# System Categories


@pytest.mark.parametrize("name", ["Travel", "Food", "Groceries"])
@pytest.mark.parametrize(("method", "body"), [("PATCH", {"name": "Mine now"}), ("DELETE", None)])
def test_a_system_category_cannot_be_changed_or_deleted(
    ada: TestClient, method: str, body: dict[str, str] | None, name: str
) -> None:
    before = ada.get("/api/categories").json()

    response = ada.request(method, f"/api/categories/{category_id(ada, name)}", json=body)

    assert response.status_code == 403
    assert response.json()["code"] == "system_category"
    assert ada.get("/api/categories").json() == before


# Another User's Categories, and ones that don't exist


def same_reply(first: Any, second: Any) -> bool:
    """Whether two replies match in everything but the request number."""
    return bool(
        first.status_code == second.status_code
        and {**first.json(), "request_number": ""} == {**second.json(), "request_number": ""}
    )


@pytest.mark.parametrize(("method", "body"), [("PATCH", {"name": "Mine now"}), ("DELETE", None)])
def test_another_users_category_looks_like_one_that_does_not_exist(
    ada: TestClient, ben: TestClient, method: str, body: dict[str, str] | None
) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]

    theirs = ben.request(method, f"/api/categories/{hobbies}", json=body)
    missing = ben.request(method, f"/api/categories/{hobbies + 1000}", json=body)

    assert theirs.status_code == 404
    assert same_reply(theirs, missing)
    assert own_categories(ada)[0]["name"] == "Hobbies"


def test_another_users_category_cannot_be_a_parent(ada: TestClient, ben: TestClient) -> None:
    hobbies = add_category(ada, "Hobbies").json()["id"]
    bens = add_category(ben, "Chess").json()["id"]

    added = add_category(ben, "Go", parent_id=hobbies)
    moved = ben.patch(f"/api/categories/{bens}", json={"parent_id": hobbies})

    assert added.status_code == moved.status_code == 404
    assert same_reply(added, add_category(ben, "Go", parent_id=hobbies + 1000))
    assert own_categories(ben)[0]["parent_id"] is None


def test_the_list_never_shows_another_users_categories(ada: TestClient, ben: TestClient) -> None:
    add_category(ada, "Hobbies")
    add_category(ada, "Coffee", parent_id=category_id(ada, "Food"))

    assert own_categories(ben) == []


# A missing login


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/categories"),
        ("POST", "/api/categories"),
        ("PATCH", "/api/categories/1"),
        ("DELETE", "/api/categories/1"),
    ],
)
def test_every_route_needs_a_login(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json={})

    assert response.status_code == 401
    assert response.json()["code"] == "not_logged_in"


# Two requests at the same moment


def test_two_changes_at_once_cannot_create_a_third_level(committed_user: int) -> None:
    factory = get_session_factory()
    with factory.begin() as session:
        hobbies = service.add_category(
            session, committed_user, name="Hobbies", kind="spending", parent_id=None
        ).id
        games = service.add_category(
            session, committed_user, name="Games", kind="spending", parent_id=None
        ).id
    outcome: list[str] = []

    def move_games_under_hobbies() -> None:
        with factory() as session:
            try:
                service.change_category(session, committed_user, games, {"parent_id": hobbies})
                session.commit()
                outcome.append("moved")
            except service.CategoryHasChildren:
                outcome.append("refused")

    with factory.begin() as adding:
        service.add_category(adding, committed_user, name="Chess", kind=None, parent_id=games)
        # The child is added but not yet saved. The move must wait, and then see it.
        thread = threading.Thread(target=move_games_under_hobbies)
        thread.start()
        thread.join(timeout=1)
        waited = thread.is_alive()

    thread.join(timeout=10)
    assert waited, "the move didn't wait for the child being added"
    assert outcome == ["refused"]

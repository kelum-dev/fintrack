"""FinTrack's rules for Categories. Knows nothing about HTTP or SQL.

Every change locks the User's row first, so one User's changes happen one after the other. Each
rule is checked by looking at other Categories, and without the lock two requests at the same
moment could both pass: one adds a child to a Category while the other moves it under a parent,
and together they make a third level.
"""

from collections.abc import Sequence
from typing import Any

from sqlalchemy.orm import Session

from app.categories import repository
from app.categories.models import Category
from app.users.repository import lock_user


class CategoryNotFound(Exception):
    """The User can see no Category with this id. It may belong to someone else."""


class SystemCategory(Exception):
    """Nobody can change or delete a system Category."""


class CategoryTooDeep(Exception):
    """The chosen parent is itself a child, or is the Category being moved."""


class CategoryHasChildren(Exception):
    """A Category with children can't be deleted or moved under another."""


class CategoryNameTaken(Exception):
    """The User can already see this name under the same parent, ignoring upper and lower case."""


def list_categories(session: Session, user_id: int) -> Sequence[Category]:
    return repository.list_categories(session, user_id)


def add_category(
    session: Session, user_id: int, *, name: str, kind: str | None, parent_id: int | None
) -> Category:
    """A top-level Category needs a kind. A child follows its parent's, so it needs none."""
    lock_user(session, user_id)
    if parent_id is not None:
        kind = find_parent(session, user_id, parent_id).kind
    if kind is None:
        raise ValueError("a top-level Category needs a kind")
    check_name(session, user_id, name=name, parent_id=parent_id)
    return repository.add_category(session, user_id, name=name, kind=kind, parent_id=parent_id)


def change_category(
    session: Session, user_id: int, category_id: int, changes: dict[str, Any]
) -> Category:
    """Rename the Category, move it, or both. A parent_id of None moves it to the top level."""
    lock_user(session, user_id)
    category = find_own(session, user_id, category_id)
    name = changes.get("name", category.name)
    parent_id = changes.get("parent_id", category.parent_id)
    kind = category.kind
    if parent_id is not None:
        parent = find_parent(session, user_id, parent_id)
        if parent.id == category.id:
            raise CategoryTooDeep
        if repository.has_children(session, user_id, category.id):
            raise CategoryHasChildren
        kind = parent.kind
    check_name(session, user_id, name=name, parent_id=parent_id, ignoring=category.id)
    category.name, category.parent_id, category.kind = name, parent_id, kind
    session.flush()
    return category


def delete_category(session: Session, user_id: int, category_id: int) -> None:
    lock_user(session, user_id)
    category = find_own(session, user_id, category_id)
    if repository.has_children(session, user_id, category.id):
        raise CategoryHasChildren
    repository.delete_category(session, category)


def find_own(session: Session, user_id: int, category_id: int) -> Category:
    category = repository.find_category(session, user_id, category_id)
    if category is None:
        raise CategoryNotFound
    if category.system:
        raise SystemCategory
    return category


def find_parent(session: Session, user_id: int, parent_id: int) -> Category:
    parent = repository.find_category(session, user_id, parent_id)
    if parent is None:
        raise CategoryNotFound
    if parent.parent_id is not None:
        raise CategoryTooDeep
    return parent


def check_name(
    session: Session,
    user_id: int,
    *,
    name: str,
    parent_id: int | None,
    ignoring: int | None = None,
) -> None:
    # The unique index can't compare a User's names with the system ones, so this looks at both.
    if repository.name_in_use(session, user_id, name=name, parent_id=parent_id, ignoring=ignoring):
        raise CategoryNameTaken

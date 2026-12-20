"""Storing and finding Categories. Every search is limited to what the User can see: their own
Categories and the system ones. Another User's is never found, as if it didn't exist."""

from collections.abc import Sequence

from sqlalchemy import ColumnElement, exists, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.categories.models import Category


def visible_to(user_id: int) -> ColumnElement[bool]:
    return or_(Category.user_id == user_id, Category.user_id.is_(None))


def list_categories(session: Session, user_id: int) -> Sequence[Category]:
    """By name, with each top-level Category followed by its children."""
    parent = aliased(Category)
    return session.scalars(
        select(Category)
        .outerjoin(parent, Category.parent_id == parent.id)
        .where(visible_to(user_id))
        .order_by(
            func.lower(func.coalesce(parent.name, Category.name)),
            Category.parent_id.is_not(None),
            func.lower(Category.name),
        )
    ).all()


def find_category(session: Session, user_id: int, category_id: int) -> Category | None:
    return session.scalar(select(Category).where(Category.id == category_id, visible_to(user_id)))


def find_category_for_transaction(
    session: Session, user_id: int, category_id: int
) -> Category | None:
    """Find the Category and keep it from being deleted until this request's changes are saved.
    Renaming it doesn't have to wait."""
    return session.scalar(
        select(Category)
        .where(Category.id == category_id, visible_to(user_id))
        .with_for_update(read=True, key_share=True)
    )


def has_children(session: Session, user_id: int, category_id: int) -> bool:
    return bool(
        session.scalar(
            select(exists().where(Category.parent_id == category_id, visible_to(user_id)))
        )
    )


def name_in_use(
    session: Session, user_id: int, *, name: str, parent_id: int | None, ignoring: int | None
) -> bool:
    """Whether the User can see this name under this parent, on a Category other than `ignoring`."""
    query = exists().where(
        visible_to(user_id),
        Category.parent_id.is_not_distinct_from(parent_id),
        func.lower(Category.name) == func.lower(name),
        Category.id.is_distinct_from(ignoring),
    )
    return bool(session.scalar(select(query)))


def add_category(
    session: Session, user_id: int, *, name: str, kind: str, parent_id: int | None
) -> Category:
    category = Category(user_id=user_id, name=name, kind=kind, parent_id=parent_id)
    session.add(category)
    session.flush()
    return category


def delete_category(session: Session, category: Category) -> None:
    session.delete(category)
    session.flush()

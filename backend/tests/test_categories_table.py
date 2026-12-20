"""Rules the categories table enforces itself, whatever code writes to it."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.categories.models import Category
from app.users.models import User


@pytest.fixture
def user_id(session: Session) -> int:
    user = User(email="ada@example.com", password_hash="not-a-real-hash", base_currency="AUD")
    session.add(user)
    session.flush()
    return user.id


def food_id(session: Session) -> int:
    return session.scalars(select(Category.id).where(Category.name == "Food")).one()


def test_two_top_level_names_that_differ_only_in_case_cannot_be_stored(
    session: Session, user_id: int
) -> None:
    # Both have an empty parent_id, which a unique index would normally treat as different.
    session.add(Category(user_id=user_id, name="Hobbies", kind="spending"))
    session.flush()
    session.add(Category(user_id=user_id, name="HOBBIES", kind="income"))

    with pytest.raises(IntegrityError, match="uq_categories_user_id_parent_id_name_lower"):
        session.flush()


def test_a_child_of_another_kind_than_its_parent_cannot_be_stored(
    session: Session, user_id: int
) -> None:
    session.add(Category(user_id=user_id, name="Coffee", kind="income", parent_id=food_id(session)))

    with pytest.raises(IntegrityError, match="fk_categories_parent_id"):
        session.flush()


def test_an_unknown_kind_cannot_be_stored(session: Session, user_id: int) -> None:
    session.add(Category(user_id=user_id, name="Hobbies", kind="transfer"))

    with pytest.raises(IntegrityError, match="ck_categories_kind"):
        session.flush()


def test_a_category_cannot_be_its_own_parent(session: Session, user_id: int) -> None:
    category = Category(user_id=user_id, name="Hobbies", kind="spending")
    session.add(category)
    session.flush()
    category.parent_id = category.id

    with pytest.raises(IntegrityError, match="ck_categories_not_its_own_parent"):
        session.flush()

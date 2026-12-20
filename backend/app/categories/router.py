from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from fastapi import APIRouter, status

from app.auth.dependencies import CurrentUserDep
from app.categories import service
from app.categories.schemas import CategoryChanges, CategoryReply, NewCategory
from app.database import SessionDep
from app.errors import ApiError, ErrorReply, not_found
from app.fields import RowId

router = APIRouter(prefix="/categories", tags=["categories"])


def errors(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """Describes the possible errors in /api/docs."""
    return {status: {"model": ErrorReply} for status in statuses}


@contextmanager
def rules_as_replies() -> Iterator[None]:
    """Turn each broken rule into its reply, the same way for every route."""
    try:
        yield
    except service.CategoryNotFound:
        raise not_found() from None
    except service.SystemCategory:
        raise ApiError(
            403, "system_category", "System Categories can't be changed or deleted."
        ) from None
    except service.CategoryTooDeep:
        raise ApiError(
            422,
            "category_too_deep",
            "The parent must be another Category at the top level.",
            fields=["parent_id"],
        ) from None
    except service.CategoryHasChildren:
        raise ApiError(
            409, "category_has_children", "Move or delete this Category's children first."
        ) from None
    except service.CategoryNameTaken:
        raise ApiError(
            409, "category_name_taken", "There is already a Category with this name here."
        ) from None


@router.get("")
def list_categories(user: CurrentUserDep, session: SessionDep) -> list[CategoryReply]:
    """List the system Categories and your own by name, each followed by its children."""
    categories = service.list_categories(session, user.id)
    return [CategoryReply.model_validate(category) for category in categories]


@router.post("", status_code=status.HTTP_201_CREATED, responses=errors(404, 409))
def add_category(body: NewCategory, user: CurrentUserDep, session: SessionDep) -> CategoryReply:
    """Add a Category at the top level, or under one of yours or the system's."""
    with rules_as_replies():
        category = service.add_category(
            session, user.id, name=body.name, kind=body.kind, parent_id=body.parent_id
        )
    return CategoryReply.model_validate(category)


@router.patch("/{category_id}", responses=errors(403, 404, 409))
def change_category(
    category_id: RowId, body: CategoryChanges, user: CurrentUserDep, session: SessionDep
) -> CategoryReply:
    """Rename one of your Categories, move it, or both."""
    with rules_as_replies():
        category = service.change_category(
            session, user.id, category_id, body.model_dump(exclude_unset=True)
        )
    return CategoryReply.model_validate(category)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=errors(403, 404, 409),
)
def delete_category(category_id: RowId, user: CurrentUserDep, session: SessionDep) -> None:
    """Delete one of your Categories, if it has no children."""
    with rules_as_replies():
        service.delete_category(session, user.id, category_id)

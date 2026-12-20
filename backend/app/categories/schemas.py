from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)

from app.fields import Name, RequestBody, RowId

Kind = Literal["spending", "income"]


class NewCategory(RequestBody):
    """Give a kind for a top-level Category, or a parent_id for a child, which follows its
    parent's kind."""

    name: Name
    parent_id: RowId | None = None
    # Checked even when left out, so that a missing kind is noticed.
    kind: Annotated[Kind | None, Field(validate_default=True)] = None

    @field_validator("kind")
    @classmethod
    def kind_or_parent(cls, kind: Kind | None, info: ValidationInfo) -> Kind | None:
        # parent_id is absent here if it was invalid itself, which is reported on its own.
        if "parent_id" in info.data and (kind is None) == (info.data["parent_id"] is None):
            raise ValueError("a top-level Category needs a kind, and a child can't have its own")
        return kind


class CategoryChanges(RequestBody):
    """Only the details sent are changed. A parent_id of null moves the Category to the top
    level, where it keeps its kind."""

    name: Name | None = None
    parent_id: RowId | None = None

    @field_validator("name")
    @classmethod
    def refuse_null(cls, name: str | None) -> str | None:
        if name is None:
            raise ValueError("can't be removed")
        return name


class CategoryReply(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: Kind
    parent_id: int | None
    system: bool

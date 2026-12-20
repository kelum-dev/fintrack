"""Kinds of input that several features share, limited to what PostgreSQL can hold. Without the
limits, an unusual value would reach the database and come back as an unexpected error."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

LARGEST_ID = 2**63 - 1


class RequestBody(BaseModel):
    """The parent of every request body. It refuses fields it doesn't know, because ignoring a
    misspelled one would report success for a change that was never made."""

    model_config = ConfigDict(extra="forbid")


def refuse_null_character(text: str) -> str:
    if "\0" in text:
        raise ValueError("can't contain a null character")
    return text


RowId = Annotated[int, Field(ge=1, le=LARGEST_ID)]

# What people call their Accounts and Categories.
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    AfterValidator(refuse_null_character),
]

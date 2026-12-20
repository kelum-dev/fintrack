import datetime as dt
import re
from decimal import Decimal
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from app.fields import LARGEST_ID, Name, RequestBody, RowId, refuse_null_character
from app.money import Amount

DATE_TEXT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def refuse_other_forms(value: Any) -> Any:
    # Pydantic would also accept a time of midnight, or a number of seconds since 1970.
    if not isinstance(value, str) or not DATE_TEXT.fullmatch(value):
        raise ValueError('a date is text such as "2026-11-03"')
    return value


def refuse_zero(amount: Decimal) -> Decimal:
    if amount == 0:
        raise ValueError("can't be zero")
    return amount


LARGEST_PAGE_SIZE = 200
# Keeps the number of Transactions to skip within what PostgreSQL can hold.
LAST_PAGE = LARGEST_ID // LARGEST_PAGE_SIZE

DateOnly = Annotated[dt.date, BeforeValidator(refuse_other_forms)]
AmountMoved = Annotated[Amount, AfterValidator(refuse_zero)]
Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
    AfterValidator(refuse_null_character),
]
Note = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=1000),
    AfterValidator(refuse_null_character),
]


class NewTransaction(RequestBody):
    account_id: RowId
    date: DateOnly
    amount: AmountMoved
    description: Description
    merchant: Name | None = None
    category_id: RowId | None = None
    note: Note | None = None


class TransactionChanges(RequestBody):
    """Only the details sent are changed. Sending null removes a merchant, category_id or note."""

    account_id: RowId | None = None
    date: DateOnly | None = None
    amount: AmountMoved | None = None
    description: Description | None = None
    merchant: Name | None = None
    category_id: RowId | None = None
    note: Note | None = None

    @field_validator("account_id", "date", "amount", "description", mode="before")
    @classmethod
    def refuse_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("can't be removed")
        return value


class TransactionReply(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: int
    date: dt.date
    amount: Amount
    description: str
    merchant: str | None
    category_id: int | None
    note: str | None
    # Set on both Transactions of a Transfer, which are changed through it.
    transfer_id: int | None


class TransactionQuery(BaseModel):
    """What can follow the ? in the address of the list."""

    # A misspelled filter is refused. Ignoring it would show Transactions that should be left out.
    model_config = ConfigDict(extra="forbid")

    date_from: DateOnly | None = None
    date_to: DateOnly | None = None
    account_id: RowId | None = None
    category_id: RowId | None = None
    amount_min: Amount | None = None
    amount_max: Amount | None = None
    text: Description | None = None
    page: Annotated[int, Field(ge=1, le=LAST_PAGE)] = 1
    page_size: Annotated[int, Field(ge=1, le=LARGEST_PAGE_SIZE)] = 50


class TransactionPage(BaseModel):
    """One page of the list. The total counts the Transactions on every page."""

    items: list[TransactionReply]
    total: int
    page: int
    page_size: int

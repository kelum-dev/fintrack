import datetime as dt
from decimal import Decimal
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, field_validator

from app.fields import RequestBody, RowId
from app.money import Amount
from app.transactions.schemas import DateOnly, Note


def refuse_zero_or_less(amount: Decimal) -> Decimal:
    if amount <= 0:
        raise ValueError("must be more than zero")
    return amount


PositiveAmount = Annotated[Amount, AfterValidator(refuse_zero_or_less)]


class NewTransfer(RequestBody):
    from_account_id: RowId
    to_account_id: RowId
    date: DateOnly
    amount: PositiveAmount
    note: Note | None = None


class TransferChanges(RequestBody):
    """Only the details sent are changed. Sending null removes the note."""

    from_account_id: RowId | None = None
    to_account_id: RowId | None = None
    date: DateOnly | None = None
    amount: PositiveAmount | None = None
    note: Note | None = None

    @field_validator("from_account_id", "to_account_id", "date", "amount", mode="before")
    @classmethod
    def refuse_null(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("can't be removed")
        return value


class TransferReply(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_account_id: int
    to_account_id: int
    date: dt.date
    amount: Amount
    note: str | None

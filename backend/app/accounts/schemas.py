from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator

from app.fields import Name, RequestBody
from app.money import Amount, Total

AccountType = Literal["checking", "savings", "credit_card", "cash"]


class NewAccount(RequestBody):
    name: Name
    type: AccountType
    opening_balance: Amount = Decimal("0")


class AccountChanges(RequestBody):
    """Only the details sent are changed. Setting archived to true archives the Account, and
    false restores it."""

    name: Name | None = None
    type: AccountType | None = None
    opening_balance: Amount | None = None
    archived: bool | None = None

    @field_validator("*", mode="before")
    @classmethod
    def refuse_null(cls, value: Any) -> Any:
        # Leaving a detail out keeps it; sending null would remove it, which no detail allows.
        if value is None:
            raise ValueError("can't be removed")
        return value


class AccountReply(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: AccountType
    opening_balance: Amount
    balance: Total
    archived: bool

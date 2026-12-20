from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from app.money import Amount

AccountType = Literal["checking", "savings", "credit_card", "cash"]
AccountName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class NewAccount(BaseModel):
    name: AccountName
    type: AccountType
    opening_balance: Amount = Decimal("0")


class AccountChanges(BaseModel):
    """Only the details sent are changed. Setting archived to true archives the Account, and
    false restores it."""

    name: AccountName | None = None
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
    archived: bool

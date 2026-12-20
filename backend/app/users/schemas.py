from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.fields import RequestBody

# Every one has two decimal places, so all amounts can be checked the same way.
Currency = Literal[
    "AUD", "CAD", "CHF", "DKK", "EUR", "GBP", "HKD", "INR", "LKR", "NOK", "NZD", "SEK", "SGD", "USD"
]


class UserReply(BaseModel):
    """What the API shows about a User. The password hash never leaves the database."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    base_currency: Currency


class UserChanges(RequestBody):
    base_currency: Currency

"""Amounts of money: exact, signed, with at most two decimal places, and sent as text."""

import re
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BeforeValidator, PlainSerializer, WithJsonSchema

# At most 12 digits before the point keeps every amount below one trillion. [0-9] is used because
# \d also matches the digits of other scripts.
AMOUNT_PATTERN = r"^-?[0-9]{1,12}(\.[0-9]{1,2})?$"
AMOUNT_TEXT = re.compile(AMOUNT_PATTERN)

# The database column that holds an amount: 14 digits, 2 of them after the point.
AMOUNT_DIGITS = 14
AMOUNT_DECIMAL_PLACES = 2


def read_amount(value: Any) -> Decimal:
    # A Decimal comes from our own code or the database, never from JSON.
    if isinstance(value, Decimal):
        return value
    # A JSON number would already have been turned into an approximate float, and extra
    # decimal places are refused rather than rounded, because rounding would store an amount
    # that the User never entered.
    if not isinstance(value, str) or not AMOUNT_TEXT.fullmatch(value):
        raise ValueError(
            'an amount is text such as "-12.50", with at most two decimal places, '
            "below one trillion"
        )
    # Adding zero turns -0 into 0, as the database does, and changes nothing else.
    return Decimal(value) + 0


def write_amount(value: Decimal) -> str:
    """Text with exactly two decimal places, such as "500.00"."""
    return f"{value:.2f}"


# Only JSON gets text. Our own code, such as a service, gets the Decimal.
Amount = Annotated[
    Decimal,
    BeforeValidator(read_amount),
    PlainSerializer(write_amount, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "pattern": AMOUNT_PATTERN, "examples": ["-12.50"]}),
]

# A sum of amounts, for replies only. It can pass one trillion, so it has no pattern.
Total = Annotated[
    Decimal,
    PlainSerializer(write_amount, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "examples": ["1250.00"]}),
]

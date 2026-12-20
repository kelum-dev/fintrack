"""Amounts, tested directly because reading and writing them is pure logic."""

from decimal import Decimal

import pytest
from pydantic import BaseModel, ValidationError

from app.money import Amount


class Holder(BaseModel):
    amount: Amount


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("12.50", Decimal("12.50")),
        ("-4", Decimal("-4")),
        ("0.5", Decimal("0.5")),
        ("999999999999.99", Decimal("999999999999.99")),  # the largest below one trillion
        ("-999999999999.99", Decimal("-999999999999.99")),
    ],
)
def test_an_amount_is_read_exactly_from_text(text: str, value: Decimal) -> None:
    assert Holder(amount=text).amount == value


@pytest.mark.parametrize(
    "sent",
    [
        "12.345",  # refused, not rounded
        "1000000000000",  # one trillion
        "1e3",
        "12.",
        ".5",
        "+5",
        "1,000",
        " 5",
        "",
        "NaN",
        "Infinity",
        "١٢",  # 12 in Arabic digits, which Decimal would accept
        "１２",  # 12 in full-width digits
        12.5,  # a JSON number would already be approximate
        12,
        None,
    ],
)
def test_anything_else_is_refused(sent: object) -> None:
    with pytest.raises(ValidationError):
        Holder(amount=sent)


@pytest.mark.parametrize(
    ("value", "text"),
    [(Decimal("500"), "500.00"), (Decimal("-4.5"), "-4.50"), (Decimal("0.00"), "0.00")],
)
def test_an_amount_is_sent_as_text_with_two_decimal_places(value: Decimal, text: str) -> None:
    assert Holder(amount=value).model_dump(mode="json") == {"amount": text}


@pytest.mark.parametrize("sent", ["-0", "-0.0", "-0.00"])
def test_zero_has_no_sign(sent: str) -> None:
    assert Holder(amount=sent).model_dump(mode="json") == {"amount": "0.00"}


def test_the_documentation_describes_an_amount_as_text() -> None:
    schema = Holder.model_json_schema()["properties"]["amount"]

    assert schema["type"] == "string"


def test_our_own_code_gets_an_exact_decimal_and_only_json_gets_text() -> None:
    holder = Holder(amount="-12.50")

    assert holder.model_dump() == {"amount": Decimal("-12.50")}
    assert holder.model_dump(mode="json") == {"amount": "-12.50"}

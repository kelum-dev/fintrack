from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    Text,
    false,
    func,
    select,
)
from sqlalchemy.orm import Mapped, column_property, mapped_column

from app.database import Base
from app.money import AMOUNT_DECIMAL_PLACES, AMOUNT_DIGITS
from app.transactions.models import Transaction

ACCOUNT_TYPES = ("checking", "savings", "credit_card", "cash")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(Text)
    type: Mapped[str] = mapped_column(Text)
    # Money owed, as on a credit card, is negative.
    opening_balance: Mapped[Decimal] = mapped_column(Numeric(AMOUNT_DIGITS, AMOUNT_DECIMAL_PLACES))
    archived: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Not a column: PostgreSQL adds it up whenever it is asked for. Deferred means that a search
    # for an Account leaves it out until something reads it.
    balance: Mapped[Decimal] = column_property(
        opening_balance
        + select(func.coalesce(func.sum(Transaction.amount), 0))
        .where(Transaction.account_id == id)
        .scalar_subquery(),
        deferred=True,
    )

    __table_args__ = (
        # Also serves every search for one User's Accounts, because it starts with user_id.
        Index("uq_accounts_user_id_name_lower", user_id, func.lower(name), unique=True),
        # Text with a check, rather than a PostgreSQL enum, which is awkward to change later.
        CheckConstraint(
            "type IN (" + ", ".join(f"'{kind}'" for kind in ACCOUNT_TYPES) + ")", name="type"
        ),
        CheckConstraint("length(name) BETWEEN 1 AND 100", name="name_length"),
    )

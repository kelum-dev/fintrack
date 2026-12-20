import datetime as dt
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.money import AMOUNT_DECIMAL_PLACES, AMOUNT_DIGITS


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    # Also says whose Transaction it is: the Account's User. A second copy of the owner here
    # could disagree with the Account's.
    account_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("accounts.id"))
    date: Mapped[dt.date] = mapped_column(Date)
    # Money out is negative and money in is positive.
    amount: Mapped[Decimal] = mapped_column(Numeric(AMOUNT_DIGITS, AMOUNT_DECIMAL_PLACES))
    description: Mapped[str] = mapped_column(Text)
    merchant: Mapped[str | None] = mapped_column(Text)
    # Deleting a Category empties this, and the Transaction stays.
    category_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("categories.id", ondelete="SET NULL")
    )
    note: Mapped[str | None] = mapped_column(Text)
    # Filled in on both Transactions of a Transfer. Deleting the Transfer deletes them both.
    transfer_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("transfers.id", ondelete="CASCADE")
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        # Find one Account's or Category's Transactions, already in date order. They also serve the
        # links to those tables, because each starts with the linking column.
        Index("ix_transactions_account_id_date", account_id, date),
        Index("ix_transactions_category_id_date", category_id, date),
        # A Transfer has at most one Transaction with money out and one with money in.
        Index(
            "uq_transactions_transfer_id_money_in",
            transfer_id,
            amount > 0,
            unique=True,
            postgresql_where=transfer_id.is_not(None),
        ),
        CheckConstraint(
            "transfer_id IS NULL OR category_id IS NULL", name="transfer_without_category"
        ),
        CheckConstraint("amount <> 0", name="amount_not_zero"),
        CheckConstraint("length(description) BETWEEN 1 AND 500", name="description_length"),
        CheckConstraint("length(merchant) BETWEEN 1 AND 100", name="merchant_length"),
        CheckConstraint("length(note) BETWEEN 1 AND 1000", name="note_length"),
    )

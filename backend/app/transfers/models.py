import datetime as dt
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, Identity, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.transactions.models import Transaction


class Transfer(Base):
    """Links two Transactions, which hold all the details. A second copy of the amount or date
    here could disagree with theirs."""

    __tablename__ = "transfers"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Money out comes first, because its amount is negative. viewonly because PostgreSQL deletes
    # the Transactions together with the Transfer.
    transactions: Mapped[list[Transaction]] = relationship(
        order_by=Transaction.amount, viewonly=True
    )

    @property
    def money_out(self) -> Transaction:
        return self.transactions[0]

    @property
    def money_in(self) -> Transaction:
        return self.transactions[1]

    @property
    def from_account_id(self) -> int:
        return self.money_out.account_id

    @property
    def to_account_id(self) -> int:
        return self.money_in.account_id

    @property
    def date(self) -> dt.date:
        return self.money_out.date

    @property
    def amount(self) -> Decimal:
        return self.money_in.amount

    @property
    def note(self) -> str | None:
        return self.money_out.note

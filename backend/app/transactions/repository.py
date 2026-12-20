"""Storing and finding Transactions. A Transaction belongs to whoever owns its Account, so every
search goes through the Account. Another User's is never found, as if it didn't exist."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.categories.models import Category
from app.transactions.models import Transaction


@dataclass(frozen=True)
class TransactionFilters:
    """What to look for. A filter that is None is off, and both ends of a range are included."""

    date_from: dt.date | None = None
    date_to: dt.date | None = None
    account_id: int | None = None
    category_id: int | None = None
    amount_min: Decimal | None = None
    amount_max: Decimal | None = None
    text: str | None = None


def add_transaction(session: Session, details: dict[str, Any]) -> Transaction:
    transaction = Transaction(**details)
    session.add(transaction)
    session.flush()
    return transaction


def find_transaction(session: Session, user_id: int, transaction_id: int) -> Transaction | None:
    return session.scalar(
        select(Transaction)
        .join(Account, Transaction.account_id == Account.id)
        .where(Transaction.id == transaction_id, Account.user_id == user_id)
    )


def conditions(filters: TransactionFilters) -> list[ColumnElement[bool]]:
    """One condition for each filter that is on."""
    found: list[ColumnElement[bool]] = []
    if filters.date_from is not None:
        found.append(Transaction.date >= filters.date_from)
    if filters.date_to is not None:
        found.append(Transaction.date <= filters.date_to)
    if filters.account_id is not None:
        found.append(Transaction.account_id == filters.account_id)
    if filters.category_id is not None:
        category_and_children = select(Category.id).where(
            or_(Category.id == filters.category_id, Category.parent_id == filters.category_id)
        )
        found.append(Transaction.category_id.in_(category_and_children))
    if filters.amount_min is not None:
        found.append(Transaction.amount >= filters.amount_min)
    if filters.amount_max is not None:
        found.append(Transaction.amount <= filters.amount_max)
    if filters.text is not None:
        # autoescape makes % and _ ordinary characters. Otherwise they would match anything.
        found.append(
            or_(
                Transaction.description.icontains(filters.text, autoescape=True),
                Transaction.merchant.icontains(filters.text, autoescape=True),
            )
        )
    return found


def list_transactions(
    session: Session, user_id: int, filters: TransactionFilters, *, page: int, page_size: int
) -> tuple[Sequence[Transaction], int]:
    """One page of the User's Transactions that match every filter, newest first, and how many
    match on all pages."""
    matching = (
        select(Transaction)
        .join(Account, Transaction.account_id == Account.id)
        .where(Account.user_id == user_id, *conditions(filters))
    )
    total = session.scalar(matching.with_only_columns(func.count()))
    items = session.scalars(
        # The id settles the order within one date. Without it, PostgreSQL could order them
        # differently for each page, and one could appear twice or never.
        matching.order_by(Transaction.date.desc(), Transaction.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return items, total or 0


def delete_transaction(session: Session, transaction: Transaction) -> None:
    session.delete(transaction)
    session.flush()

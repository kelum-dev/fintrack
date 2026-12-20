"""Storing and finding Transactions. A Transaction belongs to whoever owns its Account, so every
search goes through the Account. Another User's is never found, as if it didn't exist."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.transactions.models import Transaction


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


def delete_transaction(session: Session, transaction: Transaction) -> None:
    session.delete(transaction)
    session.flush()

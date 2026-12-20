"""Storing and finding Transfers. A Transfer belongs to whoever owns its Transactions' Accounts.
Another User's is never found, as if it didn't exist."""

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.accounts.models import Account
from app.transactions.models import Transaction
from app.transfers.models import Transfer


def add_transfer(session: Session) -> Transfer:
    """The link alone. Its two Transactions are added after it, with its id."""
    transfer = Transfer()
    session.add(transfer)
    session.flush()
    return transfer


def find_transfer(
    session: Session, user_id: int, transfer_id: int, *, lock: bool = False
) -> Transfer | None:
    """With a lock, another request that wants to change the Transfer waits until this one's
    changes are saved."""
    belongs_to_user = exists().where(
        Transaction.transfer_id == Transfer.id,
        Transaction.account_id == Account.id,
        Account.user_id == user_id,
    )
    query = select(Transfer).where(Transfer.id == transfer_id, belongs_to_user)
    if lock:
        query = query.with_for_update(of=Transfer)
    return session.scalar(query)


def delete_transfer(session: Session, transfer: Transfer) -> None:
    """PostgreSQL deletes its two Transactions with it."""
    session.delete(transfer)
    session.flush()

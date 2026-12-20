"""FinTrack's rules for Transfers. Knows nothing about HTTP or SQL.

A Transfer is two Transactions: money out of one Account and the same amount into another. They
are only ever added, changed and deleted together, so a Transfer never creates or loses money.
"""

import datetime as dt
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.transactions.repository import add_transaction
from app.transactions.service import check_account, check_date
from app.transfers import repository
from app.transfers.models import Transfer

# Shown in the Transaction list. Account names are left out, because they can change later.
DESCRIPTION = "Transfer"


class TransferNotFound(Exception):
    """No Transfer with this id belongs to the User. It may belong to someone else."""


class SameAccount(Exception):
    """Money can't move from an Account to itself."""


def add_transfer(
    session: Session,
    user_id: int,
    *,
    from_account_id: int,
    to_account_id: int,
    date: dt.date,
    amount: Decimal,
    note: str | None,
) -> Transfer:
    """Raises SameAccount, or FutureDate, AccountNotFound or AccountArchived, as a new Transaction
    does."""
    if from_account_id == to_account_id:
        raise SameAccount
    check_date(date)
    check_account(session, user_id, from_account_id)
    check_account(session, user_id, to_account_id)
    transfer = repository.add_transfer(session)
    shared = {
        "transfer_id": transfer.id,
        "date": date,
        "description": DESCRIPTION,
        "note": note,
    }
    # If either fails, the session undoes everything in this request.
    add_transaction(session, shared | {"account_id": from_account_id, "amount": -amount})
    add_transaction(session, shared | {"account_id": to_account_id, "amount": amount})
    return transfer


def get_transfer(
    session: Session, user_id: int, transfer_id: int, *, lock: bool = False
) -> Transfer:
    transfer = repository.find_transfer(session, user_id, transfer_id, lock=lock)
    if transfer is None:
        raise TransferNotFound
    return transfer


def change_transfer(
    session: Session, user_id: int, transfer_id: int, changes: dict[str, Any]
) -> Transfer:
    """Change the given details of both Transactions, under the same rules as a new Transfer's.

    A Transfer that already involves an archived Account can still be corrected.
    """
    # Without the lock, two requests could each change one side to the same Account.
    transfer = get_transfer(session, user_id, transfer_id, lock=True)
    money_out, money_in = transfer.money_out, transfer.money_in
    from_account_id = changes.get("from_account_id", money_out.account_id)
    to_account_id = changes.get("to_account_id", money_in.account_id)
    if from_account_id == to_account_id:
        raise SameAccount
    for account_id in {from_account_id, to_account_id} - {
        money_out.account_id,
        money_in.account_id,
    }:
        check_account(session, user_id, account_id)
    if "date" in changes:
        check_date(changes["date"])

    money_out.account_id, money_in.account_id = from_account_id, to_account_id
    if "amount" in changes:
        money_out.amount, money_in.amount = -changes["amount"], changes["amount"]
    for field in {"date", "note"} & changes.keys():
        setattr(money_out, field, changes[field])
        setattr(money_in, field, changes[field])
    session.flush()
    return transfer


def delete_transfer(session: Session, user_id: int, transfer_id: int) -> None:
    repository.delete_transfer(session, get_transfer(session, user_id, transfer_id, lock=True))

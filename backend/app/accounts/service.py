"""FinTrack's rules for Accounts. Knows nothing about HTTP or SQL."""

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.accounts import repository
from app.accounts.models import Account
from app.users.repository import lock_user_for_new_account


class AccountNotFound(Exception):
    """No Account with this id belongs to the User. It may belong to someone else."""


def add_account(
    session: Session, user_id: int, *, name: str, type: str, opening_balance: Decimal
) -> Account:
    """Raises AccountNameTaken from the repository."""
    # Waits for a base currency change in progress, so the new Account can't slip in between
    # its "no Accounts yet" check and its save.
    lock_user_for_new_account(session, user_id)
    return repository.add_account(
        session, user_id, name=name, type=type, opening_balance=opening_balance
    )


def list_accounts(session: Session, user_id: int, *, include_archived: bool) -> Sequence[Account]:
    return repository.list_accounts(session, user_id, include_archived=include_archived)


def get_account(session: Session, user_id: int, account_id: int) -> Account:
    account = repository.find_account(session, user_id, account_id)
    if account is None:
        raise AccountNotFound
    return account


def change_account(
    session: Session, user_id: int, account_id: int, changes: dict[str, Any]
) -> Account:
    """Change the given details: name, type, opening_balance, archived.

    Archiving keeps the history and leaves the Account out of the normal list. Raises
    AccountNotFound, or AccountNameTaken from the repository.
    """
    account = get_account(session, user_id, account_id)
    for field, value in changes.items():
        setattr(account, field, value)
    repository.save(session)
    return account


def delete_account(session: Session, user_id: int, account_id: int) -> None:
    """An Account with Transactions can only be archived. Raises AccountNotFound, or
    AccountHasTransactions from the repository."""
    repository.delete_account(session, get_account(session, user_id, account_id))

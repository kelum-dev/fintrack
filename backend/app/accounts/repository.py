"""Storing and finding Accounts. Every query names the User, so no query can reach another
User's Accounts: asking for one finds nothing, exactly as if it didn't exist."""

from collections.abc import Sequence
from decimal import Decimal

from psycopg import errors
from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, undefer

from app.accounts.models import Account

NAME_INDEX = "uq_accounts_user_id_name_lower"
TRANSACTIONS_LINK = "fk_transactions_account_id"


class AccountNameTaken(Exception):
    """The User already has an Account with this name, ignoring upper and lower case."""


class AccountHasTransactions(Exception):
    """Deleting the Account would leave its Transactions without one."""


def save(session: Session) -> None:
    """Save now, so the unique index on names decides, even for two requests at once."""
    try:
        session.flush()
    except IntegrityError as error:
        if isinstance(error.orig, errors.UniqueViolation) and (
            error.orig.diag.constraint_name == NAME_INDEX
        ):
            raise AccountNameTaken from None
        raise


def add_account(
    session: Session, user_id: int, *, name: str, type: str, opening_balance: Decimal
) -> Account:
    account = Account(user_id=user_id, name=name, type=type, opening_balance=opening_balance)
    session.add(account)
    save(session)
    # Reads back what the database filled in, such as archived = false.
    session.refresh(account)
    return account


def list_accounts(session: Session, user_id: int, *, include_archived: bool) -> Sequence[Account]:
    # undefer adds up every balance in this one query, instead of one more query per Account.
    query = select(Account).where(Account.user_id == user_id).options(undefer(Account.balance))
    if not include_archived:
        query = query.where(Account.archived.is_(False))
    return session.scalars(query.order_by(func.lower(Account.name), Account.id)).all()


def find_account(session: Session, user_id: int, account_id: int) -> Account | None:
    return session.scalar(
        select(Account).where(Account.id == account_id, Account.user_id == user_id)
    )


def find_account_for_new_transaction(
    session: Session, user_id: int, account_id: int
) -> Account | None:
    """Find the Account and take a shared lock on it. Archiving or deleting it at the same moment
    waits, or makes this wait and then see the result. Two new Transactions don't wait for each
    other."""
    return session.scalar(
        select(Account)
        .where(Account.id == account_id, Account.user_id == user_id)
        .with_for_update(read=True)
        .execution_options(populate_existing=True)
    )


def delete_account(session: Session, account: Account) -> None:
    session.delete(account)
    try:
        # The database refuses if any Transaction points here, even one being added right now.
        session.flush()
    except IntegrityError as error:
        if isinstance(error.orig, errors.ForeignKeyViolation) and (
            error.orig.diag.constraint_name == TRANSACTIONS_LINK
        ):
            raise AccountHasTransactions from None
        raise


def user_has_accounts(session: Session, user_id: int) -> bool:
    """Archived Accounts count too: their opening balances are still in the base currency."""
    return bool(session.scalar(select(exists().where(Account.user_id == user_id))))

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.accounts.service import AccountNotFound
from app.auth.dependencies import CurrentUserDep
from app.categories.service import CategoryNotFound
from app.database import SessionDep
from app.errors import ApiError, errors, not_found
from app.fields import RowId
from app.transactions import service
from app.transactions.repository import TransactionFilters
from app.transactions.schemas import (
    NewTransaction,
    TransactionChanges,
    TransactionPage,
    TransactionQuery,
    TransactionReply,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])


@contextmanager
def rules_as_replies() -> Iterator[None]:
    """Turn each broken rule into its reply, the same way for every route."""
    try:
        yield
    except (service.TransactionNotFound, AccountNotFound, CategoryNotFound):
        raise not_found() from None
    except service.AccountArchived:
        raise ApiError(
            409, "account_archived", "An archived Account takes no new Transactions."
        ) from None
    except service.PartOfTransfer:
        raise ApiError(
            409,
            "part_of_transfer",
            "This Transaction is part of a Transfer. Change or delete the Transfer instead.",
        ) from None
    except service.FutureDate:
        raise ApiError(
            422, "future_date", "The date can't be in the future.", fields=["date"]
        ) from None


@router.get("", responses=errors(404))
def list_transactions(
    query: Annotated[TransactionQuery, Query()], user: CurrentUserDep, session: SessionDep
) -> TransactionPage:
    """List your Transactions, newest first, one page at a time.

    Combine any filters; a Transaction must match all of them. Both ends of a range are included,
    and amounts are signed, so money out is below zero. A Category includes its children. Text is
    looked for in the description and the Merchant.
    """
    filters = TransactionFilters(**query.model_dump(exclude={"page", "page_size"}))
    with rules_as_replies():
        items, total = service.list_transactions(
            session, user.id, filters, page=query.page, page_size=query.page_size
        )
    return TransactionPage(
        items=[TransactionReply.model_validate(item) for item in items],
        total=total,
        page=query.page,
        page_size=query.page_size,
    )


@router.post("", status_code=status.HTTP_201_CREATED, responses=errors(404, 409))
def add_transaction(
    body: NewTransaction, user: CurrentUserDep, session: SessionDep
) -> TransactionReply:
    """Add a Transaction to one of your Accounts. Money out is a negative amount."""
    with rules_as_replies():
        transaction = service.add_transaction(session, user.id, body.model_dump())
    return TransactionReply.model_validate(transaction)


@router.get("/{transaction_id}", responses=errors(404))
def show_transaction(
    transaction_id: RowId, user: CurrentUserDep, session: SessionDep
) -> TransactionReply:
    with rules_as_replies():
        transaction = service.get_transaction(session, user.id, transaction_id)
    return TransactionReply.model_validate(transaction)


@router.patch("/{transaction_id}", responses=errors(404, 409))
def change_transaction(
    transaction_id: RowId, body: TransactionChanges, user: CurrentUserDep, session: SessionDep
) -> TransactionReply:
    """Change the details you send. Null removes the merchant, Category or note."""
    with rules_as_replies():
        transaction = service.change_transaction(
            session, user.id, transaction_id, body.model_dump(exclude_unset=True)
        )
    return TransactionReply.model_validate(transaction)


@router.delete(
    "/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT, responses=errors(404, 409)
)
def delete_transaction(transaction_id: RowId, user: CurrentUserDep, session: SessionDep) -> None:
    """Delete a Transaction permanently."""
    with rules_as_replies():
        service.delete_transaction(session, user.id, transaction_id)

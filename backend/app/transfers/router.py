from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, status

from app.auth.dependencies import CurrentUserDep
from app.database import SessionDep
from app.errors import ApiError, errors, not_found
from app.fields import RowId
from app.transactions.router import rules_as_replies as transaction_rules_as_replies
from app.transfers import service
from app.transfers.schemas import NewTransfer, TransferChanges, TransferReply

router = APIRouter(prefix="/transfers", tags=["transfers"])


@contextmanager
def rules_as_replies() -> Iterator[None]:
    """Turn each broken rule into its reply. The rules shared with Transactions, such as an
    archived Account, get the same replies as there."""
    with transaction_rules_as_replies():
        try:
            yield
        except service.TransferNotFound:
            raise not_found() from None
        except service.SameAccount:
            raise ApiError(
                422,
                "same_account",
                "A Transfer needs two different Accounts.",
                fields=["from_account_id", "to_account_id"],
            ) from None


@router.post("", status_code=status.HTTP_201_CREATED, responses=errors(404, 409))
def add_transfer(body: NewTransfer, user: CurrentUserDep, session: SessionDep) -> TransferReply:
    """Move a positive amount between two of your Accounts. Adds a Transaction to each."""
    with rules_as_replies():
        transfer = service.add_transfer(session, user.id, **body.model_dump())
    return TransferReply.model_validate(transfer)


@router.get("/{transfer_id}", responses=errors(404))
def show_transfer(transfer_id: RowId, user: CurrentUserDep, session: SessionDep) -> TransferReply:
    with rules_as_replies():
        transfer = service.get_transfer(session, user.id, transfer_id)
    return TransferReply.model_validate(transfer)


@router.patch("/{transfer_id}", responses=errors(404, 409))
def change_transfer(
    transfer_id: RowId, body: TransferChanges, user: CurrentUserDep, session: SessionDep
) -> TransferReply:
    """Change the details you send, on both Transactions. Null removes the note."""
    with rules_as_replies():
        transfer = service.change_transfer(
            session, user.id, transfer_id, body.model_dump(exclude_unset=True)
        )
    return TransferReply.model_validate(transfer)


@router.delete("/{transfer_id}", status_code=status.HTTP_204_NO_CONTENT, responses=errors(404))
def delete_transfer(transfer_id: RowId, user: CurrentUserDep, session: SessionDep) -> None:
    """Delete a Transfer and both its Transactions permanently."""
    with rules_as_replies():
        service.delete_transfer(session, user.id, transfer_id)

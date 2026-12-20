from typing import Any

from fastapi import APIRouter, status

from app.accounts import service
from app.accounts.repository import AccountNameTaken
from app.accounts.schemas import AccountChanges, AccountReply, NewAccount
from app.auth.dependencies import CurrentUserDep
from app.database import SessionDep
from app.errors import ApiError, ErrorReply, not_found
from app.fields import RowId

router = APIRouter(prefix="/accounts", tags=["accounts"])

NAME_TAKEN: dict[int | str, dict[str, Any]] = {409: {"model": ErrorReply}}
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"model": ErrorReply}}


def name_taken() -> ApiError:
    return ApiError(409, "account_name_taken", "You already have an Account with this name.")


@router.get("")
def list_accounts(
    user: CurrentUserDep, session: SessionDep, include_archived: bool = False
) -> list[AccountReply]:
    """List your Accounts by name. Archived ones are left out unless include_archived is true."""
    accounts = service.list_accounts(session, user.id, include_archived=include_archived)
    return [AccountReply.model_validate(account) for account in accounts]


@router.post("", status_code=status.HTTP_201_CREATED, responses=NAME_TAKEN)
def add_account(body: NewAccount, user: CurrentUserDep, session: SessionDep) -> AccountReply:
    """Add an Account. Money owed, as on a credit card, is a negative opening balance."""
    try:
        account = service.add_account(
            session,
            user.id,
            name=body.name,
            type=body.type,
            opening_balance=body.opening_balance,
        )
    except AccountNameTaken:
        raise name_taken() from None
    return AccountReply.model_validate(account)


@router.get("/{account_id}", responses=NOT_FOUND)
def show_account(account_id: RowId, user: CurrentUserDep, session: SessionDep) -> AccountReply:
    try:
        account = service.get_account(session, user.id, account_id)
    except service.AccountNotFound:
        raise not_found() from None
    return AccountReply.model_validate(account)


@router.patch("/{account_id}", responses=NOT_FOUND | NAME_TAKEN)
def change_account(
    account_id: RowId, body: AccountChanges, user: CurrentUserDep, session: SessionDep
) -> AccountReply:
    """Change the details you send, including archiving and restoring the Account."""
    try:
        account = service.change_account(
            session, user.id, account_id, body.model_dump(exclude_unset=True)
        )
    except service.AccountNotFound:
        raise not_found() from None
    except AccountNameTaken:
        raise name_taken() from None
    return AccountReply.model_validate(account)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def delete_account(account_id: RowId, user: CurrentUserDep, session: SessionDep) -> None:
    try:
        service.delete_account(session, user.id, account_id)
    except service.AccountNotFound:
        raise not_found() from None

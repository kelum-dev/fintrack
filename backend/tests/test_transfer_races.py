"""Two requests that change one Transfer at the same moment. These need real, separate database
connections that commit, so they don't use the usual test sessions."""

import datetime as dt
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.database import get_session_factory
from app.transfers import service as transfers
from tests.helpers import second_outcome


@pytest.fixture
def account_ids(committed_user: int) -> list[int]:
    with get_session_factory().begin() as session:
        return [
            accounts.add_account(
                session, committed_user, name=name, type="checking", opening_balance=Decimal(0)
            ).id
            for name in ["Everyday", "Savings", "Wallet"]
        ]


@pytest.fixture
def transfer_id(committed_user: int, account_ids: list[int]) -> int:
    """A Transfer from Everyday to Savings."""
    with get_session_factory().begin() as session:
        return transfers.add_transfer(
            session,
            committed_user,
            from_account_id=account_ids[0],
            to_account_id=account_ids[1],
            date=dt.date(2026, 11, 3),
            amount=Decimal("40.00"),
            note=None,
        ).id


def test_two_changes_at_once_cannot_make_both_accounts_the_same(
    committed_user: int, account_ids: list[int], transfer_id: int
) -> None:
    wallet = account_ids[2]

    def from_wallet(session: Session) -> None:
        transfers.change_transfer(session, committed_user, transfer_id, {"from_account_id": wallet})

    def to_wallet(session: Session) -> None:
        transfers.change_transfer(session, committed_user, transfer_id, {"to_account_id": wallet})

    assert second_outcome(from_wallet, to_wallet) == transfers.SameAccount.__name__


def test_a_change_waits_for_the_transfer_being_deleted(
    committed_user: int, transfer_id: int
) -> None:
    def delete(session: Session) -> None:
        transfers.delete_transfer(session, committed_user, transfer_id)

    def change(session: Session) -> None:
        transfers.change_transfer(session, committed_user, transfer_id, {"amount": Decimal(5)})

    assert second_outcome(delete, change) == transfers.TransferNotFound.__name__

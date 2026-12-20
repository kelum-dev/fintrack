"""Create transfers, and link transactions to them

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "transfers",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transfers")),
    )
    op.add_column("transactions", sa.Column("transfer_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        op.f("fk_transactions_transfer_id"),
        "transactions",
        "transfers",
        ["transfer_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "uq_transactions_transfer_id_money_in",
        "transactions",
        ["transfer_id", sa.literal_column("(amount > 0)")],
        unique=True,
        postgresql_where=sa.text("transfer_id IS NOT NULL"),
    )
    op.create_check_constraint(
        op.f("ck_transactions_transfer_without_category"),
        "transactions",
        "transfer_id IS NULL OR category_id IS NULL",
    )


def downgrade() -> None:
    # Dropping the column also drops its link, index and check. The Transactions stay, unlinked.
    op.drop_column("transactions", "transfer_id")
    op.drop_table("transfers")

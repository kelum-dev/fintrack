"""Index transactions by date within each account and category

Revision ID: 0005
Revises: 0004
"""

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # Each new index starts with the same column as the one it replaces, so it does that job too.
    op.create_index("ix_transactions_account_id_date", "transactions", ["account_id", "date"])
    op.create_index("ix_transactions_category_id_date", "transactions", ["category_id", "date"])
    op.drop_index("ix_transactions_account_id", table_name="transactions")
    op.drop_index("ix_transactions_category_id", table_name="transactions")


def downgrade() -> None:
    op.create_index("ix_transactions_category_id", "transactions", ["category_id"])
    op.create_index("ix_transactions_account_id", "transactions", ["account_id"])
    op.drop_index("ix_transactions_category_id_date", table_name="transactions")
    op.drop_index("ix_transactions_account_id_date", table_name="transactions")

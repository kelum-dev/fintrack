"""Create categories, with the system ones

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None

# Written out here, not imported from the app, so this migration always does the same thing.
TOP_LEVEL = {
    "spending": [
        "Housing",
        "Utilities",
        "Food",
        "Transport",
        "Health",
        "Shopping",
        "Entertainment",
        "Travel",
        "Education",
        "Fees",
        "Other spending",
    ],
    "income": ["Salary", "Interest", "Other income"],
}
CHILDREN = {"Food": ["Groceries", "Eating out"]}


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("parent_id", sa.BigInteger(), nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("kind IN ('spending', 'income')", name=op.f("ck_categories_kind")),
        sa.CheckConstraint(
            "length(name) BETWEEN 1 AND 100", name=op.f("ck_categories_name_length")
        ),
        sa.CheckConstraint("parent_id <> id", name=op.f("ck_categories_not_its_own_parent")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_categories_user_id")),
        sa.ForeignKeyConstraint(
            ["parent_id", "kind"],
            ["categories.id", "categories.kind"],
            name=op.f("fk_categories_parent_id"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_categories")),
        sa.UniqueConstraint("id", "kind", name=op.f("uq_categories_id")),
    )
    op.create_index(op.f("ix_categories_parent_id"), "categories", ["parent_id"])
    op.create_index(
        "uq_categories_user_id_parent_id_name_lower",
        "categories",
        ["user_id", "parent_id", sa.literal_column("lower(name)")],
        unique=True,
        postgresql_nulls_not_distinct=True,
    )

    add_top_level = sa.text("INSERT INTO categories (name, kind) VALUES (:name, :kind)")
    for kind, names in TOP_LEVEL.items():
        for name in names:
            op.execute(add_top_level.bindparams(name=name, kind=kind))
    add_child = sa.text(
        "INSERT INTO categories (name, kind, parent_id)"
        " SELECT :name, kind, id FROM categories WHERE name = :parent AND parent_id IS NULL"
    )
    for parent, names in CHILDREN.items():
        for name in names:
            op.execute(add_child.bindparams(name=name, parent=parent))


def downgrade() -> None:
    op.drop_table("categories")

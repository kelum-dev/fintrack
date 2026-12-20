from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    # Empty for a system Category, which every User sees.
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id"))
    # Empty for a top-level Category. The service keeps the tree to two levels.
    parent_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    name: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        # Pointing at the parent's id and kind together makes the database refuse a child whose
        # kind differs from its parent's. The unique pair is what such a link needs to point at.
        UniqueConstraint(id, kind),
        ForeignKeyConstraint([parent_id, kind], ["categories.id", "categories.kind"]),
        # Empty values normally count as different from each other, which would allow two
        # top-level Categories with one name.
        Index(
            "uq_categories_user_id_parent_id_name_lower",
            user_id,
            parent_id,
            func.lower(name),
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint("kind IN ('spending', 'income')", name="kind"),
        CheckConstraint("length(name) BETWEEN 1 AND 100", name="name_length"),
        CheckConstraint("parent_id <> id", name="not_its_own_parent"),
    )

    @property
    def system(self) -> bool:
        return self.user_id is None

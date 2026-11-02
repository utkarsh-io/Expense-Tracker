from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.expense import Expense
    from app.models.settlement import Settlement
    from app.models.user import User


class TransactionAttachment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transaction_attachments"
    __table_args__ = (
        CheckConstraint(
            "(expense_id IS NOT NULL)::int + (settlement_id IS NOT NULL)::int = 1",
            name="exactly_one_transaction",
        ),
        CheckConstraint("size_bytes > 0", name="size_positive"),
    )

    expense_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("expenses.id", ondelete="CASCADE"), index=True
    )
    settlement_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("settlements.id", ondelete="CASCADE"), index=True
    )
    uploaded_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    object_key: Mapped[str] = mapped_column(String(512), unique=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(50))
    size_bytes: Mapped[int] = mapped_column(BigInteger)

    expense: Mapped["Expense | None"] = relationship(back_populates="attachments")
    settlement: Mapped["Settlement | None"] = relationship(back_populates="attachments")
    uploaded_by_user: Mapped["User"] = relationship()

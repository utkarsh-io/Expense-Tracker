from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, Date, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.attachment import TransactionAttachment
    from app.models.group import Group
    from app.models.user import User


class Settlement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "settlements"
    __table_args__ = (
        CheckConstraint("amount_minor > 0", name="amount_minor_positive"),
        CheckConstraint(
            "paid_by_user_id <> received_by_user_id",
            name="different_users",
        ),
        Index("ix_settlements_group_settlement_date", "group_id", "settlement_date"),
    )

    group_id: Mapped[UUID] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        index=True,
    )
    paid_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    received_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    created_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    settlement_date: Mapped[date] = mapped_column(Date)
    note: Mapped[str | None] = mapped_column(String(500))

    group: Mapped["Group"] = relationship(back_populates="settlements")
    paid_by_user: Mapped["User"] = relationship(
        back_populates="settlements_paid",
        foreign_keys=[paid_by_user_id],
    )
    received_by_user: Mapped["User"] = relationship(
        back_populates="settlements_received",
        foreign_keys=[received_by_user_id],
    )
    created_by_user: Mapped["User"] = relationship(
        back_populates="settlements_created",
        foreign_keys=[created_by_user_id],
    )
    attachments: Mapped[list["TransactionAttachment"]] = relationship(
        back_populates="settlement", cascade="all, delete-orphan"
    )

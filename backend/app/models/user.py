from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, String, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.expense import Expense, ExpenseSplit
    from app.models.group import Group, GroupMember
    from app.models.group_invite import GroupInvite
    from app.models.recurring import RecurringTransaction
    from app.models.refresh_token import RefreshToken
    from app.models.settlement import Settlement


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint(
            "email = lower(btrim(email)) AND char_length(email) > 3",
            name="email_normalized",
        ),
        CheckConstraint(
            "char_length(btrim(display_name)) BETWEEN 1 AND 100",
            name="display_name_length",
        ),
    )

    email: Mapped[str] = mapped_column(String(320))
    display_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    avatar_object_key: Mapped[str | None] = mapped_column(String(512))

    created_groups: Mapped[list["Group"]] = relationship(back_populates="created_by_user")
    memberships: Mapped[list["GroupMember"]] = relationship(back_populates="user")
    created_invites: Mapped[list["GroupInvite"]] = relationship(back_populates="created_by_user")
    paid_expenses: Mapped[list["Expense"]] = relationship(
        back_populates="paid_by_user",
        foreign_keys="Expense.paid_by_user_id",
    )
    created_expenses: Mapped[list["Expense"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Expense.created_by_user_id",
    )
    expense_splits: Mapped[list["ExpenseSplit"]] = relationship(back_populates="user")
    settlements_paid: Mapped[list["Settlement"]] = relationship(
        back_populates="paid_by_user",
        foreign_keys="Settlement.paid_by_user_id",
    )
    settlements_received: Mapped[list["Settlement"]] = relationship(
        back_populates="received_by_user",
        foreign_keys="Settlement.received_by_user_id",
    )
    settlements_created: Mapped[list["Settlement"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="Settlement.created_by_user_id",
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    created_recurring_transactions: Mapped[list["RecurringTransaction"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="RecurringTransaction.created_by_user_id",
    )
    paid_recurring_transactions: Mapped[list["RecurringTransaction"]] = relationship(
        back_populates="paid_by_user",
        foreign_keys="RecurringTransaction.paid_by_user_id",
    )

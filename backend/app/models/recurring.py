from datetime import date
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ExpenseCategory, RecurrenceFrequency, RecurringStatus, TransactionType

if TYPE_CHECKING:
    from app.models.expense import Expense
    from app.models.group import Group
    from app.models.user import User


class RecurringTransaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "recurring_transactions"
    __table_args__ = (
        CheckConstraint("amount_minor > 0", name="amount_minor_positive"),
        CheckConstraint("interval_count BETWEEN 1 AND 365", name="interval_count_valid"),
        CheckConstraint("transaction_type IN ('expense', 'income')", name="transaction_type_valid"),
        CheckConstraint(
            "category IN ('other', 'food', 'groceries', 'transport', 'accommodation', "
            "'entertainment', 'shopping', 'health', 'bills', 'education', 'gifts', "
            "'sports', 'travel')",
            name="category_valid",
        ),
        CheckConstraint(
            "frequency IN ('daily', 'weekly', 'monthly', 'yearly')",
            name="frequency_valid",
        ),
        CheckConstraint("status IN ('active', 'paused', 'archived')", name="status_valid"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="end_after_start"),
    )

    group_id: Mapped[UUID] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"), index=True)
    created_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    paid_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    description: Mapped[str] = mapped_column(String(200))
    transaction_type: Mapped[str] = mapped_column(
        String(10), default=TransactionType.EXPENSE.value
    )
    category: Mapped[str] = mapped_column(String(20), default=ExpenseCategory.OTHER.value)
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency_code: Mapped[str] = mapped_column(String(3))
    split_type: Mapped[str] = mapped_column(String(10))
    split_config: Mapped[dict[str, Any]] = mapped_column(JSON)
    frequency: Mapped[str] = mapped_column(String(10), default=RecurrenceFrequency.MONTHLY.value)
    interval_count: Mapped[int] = mapped_column(Integer, default=1)
    start_date: Mapped[date] = mapped_column(Date)
    next_due_date: Mapped[date] = mapped_column(Date, index=True)
    end_date: Mapped[date | None] = mapped_column(Date)
    last_generated_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10), default=RecurringStatus.ACTIVE.value)
    auto_create: Mapped[bool] = mapped_column(Boolean, default=True)

    group: Mapped["Group"] = relationship(back_populates="recurring_transactions")
    created_by_user: Mapped["User"] = relationship(
        back_populates="created_recurring_transactions",
        foreign_keys=[created_by_user_id],
    )
    paid_by_user: Mapped["User"] = relationship(
        back_populates="paid_recurring_transactions",
        foreign_keys=[paid_by_user_id],
    )
    generated_expenses: Mapped[list["Expense"]] = relationship(back_populates="recurring_rule")

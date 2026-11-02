from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ExpenseCategory, TransactionType

if TYPE_CHECKING:
    from app.models.attachment import TransactionAttachment
    from app.models.group import Group
    from app.models.recurring import RecurringTransaction
    from app.models.user import User


class Expense(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(description)) BETWEEN 1 AND 200",
            name="description_length",
        ),
        CheckConstraint("amount_minor > 0", name="amount_minor_positive"),
        CheckConstraint(
            "currency_code ~ '^[A-Z]{3}$'",
            name="currency_code_format",
        ),
        CheckConstraint(
            "split_type IN ('equal', 'exact', 'percentage', 'shares')",
            name="split_type_valid",
        ),
        CheckConstraint(
            "transaction_type IN ('expense', 'income')",
            name="transaction_type_valid",
        ),
        CheckConstraint(
            "category IN ('other', 'food', 'groceries', 'transport', "
            "'accommodation', 'entertainment', 'shopping', 'health', 'bills', "
            "'education', 'gifts', 'sports', 'travel')",
            name="category_valid",
        ),
        Index("ix_expenses_group_expense_date", "group_id", "expense_date"),
        Index("ix_expenses_group_category", "group_id", "category"),
        Index("ix_expenses_group_transaction_type", "group_id", "transaction_type"),
        UniqueConstraint(
            "recurring_rule_id", "recurrence_date", name="uq_expenses_recurring_occurrence"
        ),
    )

    group_id: Mapped[UUID] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        index=True,
    )
    paid_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    created_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    description: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(
        String(20),
        default=ExpenseCategory.OTHER.value,
        server_default=ExpenseCategory.OTHER.value,
    )
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency_code: Mapped[str] = mapped_column(String(3))
    expense_date: Mapped[date] = mapped_column(Date)
    transaction_type: Mapped[str] = mapped_column(
        String(10),
        default=TransactionType.EXPENSE.value,
        server_default=TransactionType.EXPENSE.value,
    )
    split_type: Mapped[str] = mapped_column(String(10), server_default="exact")
    recurring_rule_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("recurring_transactions.id", ondelete="RESTRICT"), index=True
    )
    recurrence_date: Mapped[date | None] = mapped_column(Date)

    group: Mapped["Group"] = relationship(back_populates="expenses")
    paid_by_user: Mapped["User"] = relationship(
        back_populates="paid_expenses",
        foreign_keys=[paid_by_user_id],
    )
    created_by_user: Mapped["User"] = relationship(
        back_populates="created_expenses",
        foreign_keys=[created_by_user_id],
    )
    splits: Mapped[list["ExpenseSplit"]] = relationship(
        back_populates="expense",
        cascade="all, delete-orphan",
        order_by="ExpenseSplit.id",
    )
    attachments: Mapped[list["TransactionAttachment"]] = relationship(
        back_populates="expense", cascade="all, delete-orphan"
    )
    recurring_rule: Mapped["RecurringTransaction | None"] = relationship(
        back_populates="generated_expenses"
    )


class ExpenseSplit(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "expense_splits"
    __table_args__ = (
        UniqueConstraint("expense_id", "user_id", name="uq_expense_splits_expense_user"),
        CheckConstraint("amount_minor >= 0", name="amount_minor_non_negative"),
        CheckConstraint("split_value >= 0", name="split_value_non_negative"),
    )

    expense_id: Mapped[UUID] = mapped_column(
        ForeignKey("expenses.id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    split_value: Mapped[int] = mapped_column(BigInteger)

    expense: Mapped[Expense] = relationship(back_populates="splits")
    user: Mapped["User"] = relationship(back_populates="expense_splits")

"""Add recurring expense and income schedules.

Revision ID: 0011_recurring_transactions
Revises: 0010_transaction_attachments
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_recurring_transactions"
down_revision: str | None = "0010_transaction_attachments"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "recurring_transactions",
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("paid_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("description", sa.String(200), nullable=False),
        sa.Column("transaction_type", sa.String(10), nullable=False),
        sa.Column("category", sa.String(20), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("currency_code", sa.String(3), nullable=False),
        sa.Column("split_type", sa.String(10), nullable=False),
        sa.Column("split_config", sa.JSON(), nullable=False),
        sa.Column("frequency", sa.String(10), nullable=False),
        sa.Column("interval_count", sa.Integer(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("next_due_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("last_generated_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("auto_create", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount_minor > 0", name=op.f("ck_recurring_transactions_amount_minor_positive")),
        sa.CheckConstraint("interval_count BETWEEN 1 AND 365", name=op.f("ck_recurring_transactions_interval_count_valid")),
        sa.CheckConstraint("transaction_type IN ('expense', 'income')", name=op.f("ck_recurring_transactions_transaction_type_valid")),
        sa.CheckConstraint("category IN ('other', 'food', 'groceries', 'transport', 'accommodation', 'entertainment', 'shopping', 'health', 'bills', 'education', 'gifts', 'sports', 'travel')", name=op.f("ck_recurring_transactions_category_valid")),
        sa.CheckConstraint("frequency IN ('daily', 'weekly', 'monthly', 'yearly')", name=op.f("ck_recurring_transactions_frequency_valid")),
        sa.CheckConstraint("status IN ('active', 'paused', 'archived')", name=op.f("ck_recurring_transactions_status_valid")),
        sa.CheckConstraint("end_date IS NULL OR end_date >= start_date", name=op.f("ck_recurring_transactions_end_after_start")),
        sa.ForeignKeyConstraint(["group_id"], ["groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["paid_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recurring_transactions_group_id"), "recurring_transactions", ["group_id"])
    op.create_index(op.f("ix_recurring_transactions_created_by_user_id"), "recurring_transactions", ["created_by_user_id"])
    op.create_index(op.f("ix_recurring_transactions_paid_by_user_id"), "recurring_transactions", ["paid_by_user_id"])
    op.create_index(op.f("ix_recurring_transactions_next_due_date"), "recurring_transactions", ["next_due_date"])

    op.add_column("expenses", sa.Column("recurring_rule_id", sa.Uuid(), nullable=True))
    op.add_column("expenses", sa.Column("recurrence_date", sa.Date(), nullable=True))
    op.create_foreign_key(
        op.f("fk_expenses_recurring_rule_id_recurring_transactions"),
        "expenses", "recurring_transactions", ["recurring_rule_id"], ["id"], ondelete="RESTRICT"
    )
    op.create_index(op.f("ix_expenses_recurring_rule_id"), "expenses", ["recurring_rule_id"])
    op.create_unique_constraint(
        "uq_expenses_recurring_occurrence", "expenses", ["recurring_rule_id", "recurrence_date"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_expenses_recurring_occurrence", "expenses", type_="unique")
    op.drop_index(op.f("ix_expenses_recurring_rule_id"), table_name="expenses")
    op.drop_constraint(op.f("fk_expenses_recurring_rule_id_recurring_transactions"), "expenses", type_="foreignkey")
    op.drop_column("expenses", "recurrence_date")
    op.drop_column("expenses", "recurring_rule_id")
    op.drop_table("recurring_transactions")

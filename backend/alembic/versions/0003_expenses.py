"""Create expense and expense-split tables.

Revision ID: 0003_expenses
Revises: 0002_identity_and_groups
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_expenses"
down_revision: str | None = "0002_identity_and_groups"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create expenses and their per-user shares."""
    op.create_table(
        "expenses",
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("paid_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("currency_code", sa.String(length=3), nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "amount_minor > 0",
            name=op.f("ck_expenses_amount_minor_positive"),
        ),
        sa.CheckConstraint(
            "currency_code ~ '^[A-Z]{3}$'",
            name=op.f("ck_expenses_currency_code_format"),
        ),
        sa.CheckConstraint(
            "char_length(btrim(description)) BETWEEN 1 AND 200",
            name=op.f("ck_expenses_description_length"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_expenses_created_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["group_id"],
            ["groups.id"],
            name=op.f("fk_expenses_group_id_groups"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["paid_by_user_id"],
            ["users.id"],
            name=op.f("fk_expenses_paid_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_expenses")),
    )
    op.create_index(
        op.f("ix_expenses_created_by_user_id"),
        "expenses",
        ["created_by_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_expenses_group_id"),
        "expenses",
        ["group_id"],
        unique=False,
    )
    op.create_index(
        "ix_expenses_group_expense_date",
        "expenses",
        ["group_id", "expense_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_expenses_paid_by_user_id"),
        "expenses",
        ["paid_by_user_id"],
        unique=False,
    )

    op.create_table(
        "expense_splits",
        sa.Column("expense_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "amount_minor >= 0",
            name=op.f("ck_expense_splits_amount_minor_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["expense_id"],
            ["expenses.id"],
            name=op.f("fk_expense_splits_expense_id_expenses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_expense_splits_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_expense_splits")),
        sa.UniqueConstraint(
            "expense_id",
            "user_id",
            name="uq_expense_splits_expense_user",
        ),
    )
    op.create_index(
        op.f("ix_expense_splits_expense_id"),
        "expense_splits",
        ["expense_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_expense_splits_user_id"),
        "expense_splits",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove expenses and their shares."""
    op.drop_index(op.f("ix_expense_splits_user_id"), table_name="expense_splits")
    op.drop_index(op.f("ix_expense_splits_expense_id"), table_name="expense_splits")
    op.drop_table("expense_splits")
    op.drop_index(op.f("ix_expenses_paid_by_user_id"), table_name="expenses")
    op.drop_index("ix_expenses_group_expense_date", table_name="expenses")
    op.drop_index(op.f("ix_expenses_group_id"), table_name="expenses")
    op.drop_index(op.f("ix_expenses_created_by_user_id"), table_name="expenses")
    op.drop_table("expenses")

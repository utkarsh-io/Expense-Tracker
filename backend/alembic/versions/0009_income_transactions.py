"""Add income transactions.

Revision ID: 0009_income_transactions
Revises: 0008_user_avatars
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009_income_transactions"
down_revision: str | None = "0008_user_avatars"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Distinguish normal expenses from shared income."""
    op.add_column(
        "expenses",
        sa.Column(
            "transaction_type",
            sa.String(length=10),
            server_default="expense",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        op.f("ck_expenses_transaction_type_valid"),
        "expenses",
        "transaction_type IN ('expense', 'income')",
    )
    op.create_index(
        "ix_expenses_group_transaction_type",
        "expenses",
        ["group_id", "transaction_type"],
    )


def downgrade() -> None:
    """Remove income transaction support."""
    op.drop_index("ix_expenses_group_transaction_type", table_name="expenses")
    op.drop_constraint(
        op.f("ck_expenses_transaction_type_valid"),
        "expenses",
        type_="check",
    )
    op.drop_column("expenses", "transaction_type")

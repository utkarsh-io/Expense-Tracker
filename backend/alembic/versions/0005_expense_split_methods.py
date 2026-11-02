"""Store original expense split methods and inputs.

Revision ID: 0005_expense_split_methods
Revises: 0004_settlements
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005_expense_split_methods"
down_revision: str | None = "0004_settlements"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add split strategy metadata while preserving existing expenses."""
    op.add_column(
        "expenses",
        sa.Column("split_type", sa.String(length=10), server_default="exact", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_expenses_split_type_valid"),
        "expenses",
        "split_type IN ('equal', 'exact', 'percentage', 'shares')",
    )

    op.add_column(
        "expense_splits",
        sa.Column("split_value", sa.BigInteger(), nullable=True),
    )
    op.execute("UPDATE expense_splits SET split_value = amount_minor")
    op.alter_column("expense_splits", "split_value", nullable=False)
    op.create_check_constraint(
        op.f("ck_expense_splits_split_value_non_negative"),
        "expense_splits",
        "split_value >= 0",
    )


def downgrade() -> None:
    """Remove split strategy metadata."""
    op.drop_constraint(
        op.f("ck_expense_splits_split_value_non_negative"),
        "expense_splits",
        type_="check",
    )
    op.drop_column("expense_splits", "split_value")
    op.drop_constraint(
        op.f("ck_expenses_split_type_valid"),
        "expenses",
        type_="check",
    )
    op.drop_column("expenses", "split_type")

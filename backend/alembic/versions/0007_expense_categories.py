"""Add predefined expense categories.

Revision ID: 0007_expense_categories
Revises: 0006_group_metadata
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007_expense_categories"
down_revision: str | None = "0006_group_metadata"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add a category key to every expense."""
    op.add_column(
        "expenses",
        sa.Column(
            "category",
            sa.String(length=20),
            server_default="other",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        op.f("ck_expenses_category_valid"),
        "expenses",
        "category IN ('other', 'food', 'groceries', 'transport', "
        "'accommodation', 'entertainment', 'shopping', 'health', 'bills', "
        "'education', 'gifts', 'sports', 'travel')",
    )
    op.create_index(
        "ix_expenses_group_category",
        "expenses",
        ["group_id", "category"],
    )


def downgrade() -> None:
    """Remove expense categories."""
    op.drop_index("ix_expenses_group_category", table_name="expenses")
    op.drop_constraint(op.f("ck_expenses_category_valid"), "expenses", type_="check")
    op.drop_column("expenses", "category")

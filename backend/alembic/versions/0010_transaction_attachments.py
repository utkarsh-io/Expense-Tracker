"""Add image attachments to transactions.

Revision ID: 0010_transaction_attachments
Revises: 0009_income_transactions
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_transaction_attachments"
down_revision: str | None = "0009_income_transactions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "transaction_attachments",
        sa.Column("expense_id", sa.Uuid(), nullable=True),
        sa.Column("settlement_id", sa.Uuid(), nullable=True),
        sa.Column("uploaded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("object_key", sa.String(512), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(50), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "(expense_id IS NOT NULL)::int + (settlement_id IS NOT NULL)::int = 1",
            name=op.f("ck_transaction_attachments_exactly_one_transaction"),
        ),
        sa.CheckConstraint("size_bytes > 0", name=op.f("ck_transaction_attachments_size_positive")),
        sa.ForeignKeyConstraint(["expense_id"], ["expenses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["settlement_id"], ["settlements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("object_key"),
    )
    op.create_index(op.f("ix_transaction_attachments_expense_id"), "transaction_attachments", ["expense_id"])
    op.create_index(op.f("ix_transaction_attachments_settlement_id"), "transaction_attachments", ["settlement_id"])
    op.create_index(op.f("ix_transaction_attachments_uploaded_by_user_id"), "transaction_attachments", ["uploaded_by_user_id"])


def downgrade() -> None:
    op.drop_table("transaction_attachments")

"""Create recorded settlement payments.

Revision ID: 0004_settlements
Revises: 0003_expenses
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_settlements"
down_revision: str | None = "0003_expenses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the settlements table."""
    op.create_table(
        "settlements",
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("paid_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("received_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("settlement_date", sa.Date(), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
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
            name=op.f("ck_settlements_amount_minor_positive"),
        ),
        sa.CheckConstraint(
            "paid_by_user_id <> received_by_user_id",
            name=op.f("ck_settlements_different_users"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_settlements_created_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["group_id"],
            ["groups.id"],
            name=op.f("fk_settlements_group_id_groups"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["paid_by_user_id"],
            ["users.id"],
            name=op.f("fk_settlements_paid_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["received_by_user_id"],
            ["users.id"],
            name=op.f("fk_settlements_received_by_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_settlements")),
    )
    op.create_index(
        op.f("ix_settlements_created_by_user_id"),
        "settlements",
        ["created_by_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_settlements_group_id"),
        "settlements",
        ["group_id"],
        unique=False,
    )
    op.create_index(
        "ix_settlements_group_settlement_date",
        "settlements",
        ["group_id", "settlement_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_settlements_paid_by_user_id"),
        "settlements",
        ["paid_by_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_settlements_received_by_user_id"),
        "settlements",
        ["received_by_user_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove recorded settlement payments."""
    op.drop_index(op.f("ix_settlements_received_by_user_id"), table_name="settlements")
    op.drop_index(op.f("ix_settlements_paid_by_user_id"), table_name="settlements")
    op.drop_index("ix_settlements_group_settlement_date", table_name="settlements")
    op.drop_index(op.f("ix_settlements_group_id"), table_name="settlements")
    op.drop_index(op.f("ix_settlements_created_by_user_id"), table_name="settlements")
    op.drop_table("settlements")

"""Add group descriptions and predefined icon keys.

Revision ID: 0006_group_metadata
Revises: 0005_expense_split_methods
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006_group_metadata"
down_revision: str | None = "0005_expense_split_methods"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add optional descriptions and stable frontend icon keys."""
    op.add_column(
        "groups",
        sa.Column("description", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "groups",
        sa.Column(
            "icon_key",
            sa.String(length=50),
            server_default="default",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        op.f("ck_groups_description_length"),
        "groups",
        "description IS NULL OR char_length(btrim(description)) BETWEEN 1 AND 500",
    )
    op.create_check_constraint(
        op.f("ck_groups_icon_key_valid"),
        "groups",
        "icon_key IN ('default', 'beach', 'city', 'camping', 'home', "
        "'party', 'food', 'travel', 'road_trip', 'wedding', 'work', "
        "'sports', 'shopping')",
    )


def downgrade() -> None:
    """Remove group descriptions and icon keys."""
    op.drop_constraint(op.f("ck_groups_icon_key_valid"), "groups", type_="check")
    op.drop_constraint(op.f("ck_groups_description_length"), "groups", type_="check")
    op.drop_column("groups", "icon_key")
    op.drop_column("groups", "description")

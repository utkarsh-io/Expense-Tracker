"""Add user avatar object keys.

Revision ID: 0008_user_avatars
Revises: 0007_expense_categories
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008_user_avatars"
down_revision: str | None = "0007_expense_categories"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Store the key of a user's avatar in private object storage."""
    op.add_column(
        "users",
        sa.Column("avatar_object_key", sa.String(length=512), nullable=True),
    )


def downgrade() -> None:
    """Remove user avatar object keys."""
    op.drop_column("users", "avatar_object_key")

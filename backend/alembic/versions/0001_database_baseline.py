"""Establish database migration tracking.

Revision ID: 0001_database_baseline
Revises:
"""

from collections.abc import Sequence

revision: str = "0001_database_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply the migration."""
    pass


def downgrade() -> None:
    """Revert the migration."""
    pass

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.group import Group
    from app.models.user import User


class GroupInvite(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "group_invites"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_group_invites_token_hash"),
        CheckConstraint("expires_at > created_at", name="expiry_after_creation"),
        Index("ix_group_invites_group_active", "group_id", "revoked_at"),
    )

    group_id: Mapped[UUID] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64))
    created_by_user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    group: Mapped["Group"] = relationship(back_populates="invites")
    created_by_user: Mapped["User"] = relationship(back_populates="created_invites")

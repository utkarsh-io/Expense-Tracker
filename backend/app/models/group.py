from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import GroupIcon, GroupRole, MembershipStatus

if TYPE_CHECKING:
    from app.models.expense import Expense
    from app.models.group_invite import GroupInvite
    from app.models.recurring import RecurringTransaction
    from app.models.settlement import Settlement
    from app.models.user import User


def _enum_values(enum_class: type[GroupRole] | type[MembershipStatus]) -> list[str]:
    return [item.value for item in enum_class]


class Group(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "groups"
    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(name)) BETWEEN 1 AND 100",
            name="name_length",
        ),
        CheckConstraint(
            "currency_code ~ '^[A-Z]{3}$'",
            name="currency_code_format",
        ),
        CheckConstraint(
            "description IS NULL OR char_length(btrim(description)) BETWEEN 1 AND 500",
            name="description_length",
        ),
        CheckConstraint(
            "icon_key IN ('default', 'beach', 'city', 'camping', 'home', "
            "'party', 'food', 'travel', 'road_trip', 'wedding', 'work', "
            "'sports', 'shopping')",
            name="icon_key_valid",
        ),
    )

    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500))
    icon_key: Mapped[str] = mapped_column(
        String(50),
        default=GroupIcon.DEFAULT.value,
        server_default=GroupIcon.DEFAULT.value,
    )
    currency_code: Mapped[str] = mapped_column(String(3))
    created_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )

    created_by_user: Mapped["User"] = relationship(back_populates="created_groups")
    members: Mapped[list["GroupMember"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    invites: Mapped[list["GroupInvite"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    expenses: Mapped[list["Expense"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    settlements: Mapped[list["Settlement"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
    )
    recurring_transactions: Mapped[list["RecurringTransaction"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )


class GroupMember(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_group_members_group_user"),
        CheckConstraint(
            "(status = 'active' AND left_at IS NULL) OR "
            "(status IN ('left', 'removed') AND left_at IS NOT NULL)",
            name="status_matches_left_at",
        ),
        Index(
            "uq_group_members_active_owner",
            "group_id",
            unique=True,
            postgresql_where=text("role = 'owner' AND status = 'active'"),
        ),
    )

    group_id: Mapped[UUID] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    role: Mapped[GroupRole] = mapped_column(
        Enum(
            GroupRole,
            name="group_role",
            native_enum=False,
            create_constraint=True,
            values_callable=_enum_values,
        ),
        default=GroupRole.MEMBER,
        server_default=GroupRole.MEMBER.value,
    )
    status: Mapped[MembershipStatus] = mapped_column(
        Enum(
            MembershipStatus,
            name="membership_status",
            native_enum=False,
            create_constraint=True,
            values_callable=_enum_values,
        ),
        default=MembershipStatus.ACTIVE,
        server_default=MembershipStatus.ACTIVE.value,
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    group: Mapped[Group] = relationship(back_populates="members")
    user: Mapped["User"] = relationship(back_populates="memberships")

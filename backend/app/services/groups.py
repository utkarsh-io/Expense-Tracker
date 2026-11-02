from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models.enums import GroupRole, MembershipStatus
from app.models.group import Group, GroupMember
from app.models.user import User


class GroupCreationError(ValueError):
    pass


class GroupOwnerAccessRequiredError(ValueError):
    pass


class GroupUpdateError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class GroupAccess:
    group: Group
    membership: GroupMember


@dataclass(frozen=True, slots=True)
class GroupDetails:
    access: GroupAccess
    members: list[GroupMember]


def create_group(
    session: Session,
    *,
    current_user: User,
    name: str,
    currency_code: str,
    description: str | None = None,
    icon_key: str = "default",
) -> GroupAccess:
    group = Group(
        name=name.strip(),
        description=description,
        icon_key=icon_key,
        currency_code=currency_code.upper(),
        created_by_user_id=current_user.id,
    )
    owner_membership = GroupMember(
        group=group,
        user_id=current_user.id,
        role=GroupRole.OWNER,
        status=MembershipStatus.ACTIVE,
    )
    session.add_all([group, owner_membership])

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise GroupCreationError from exc

    session.refresh(group)
    session.refresh(owner_membership)
    return GroupAccess(group=group, membership=owner_membership)


def update_group(
    session: Session,
    *,
    group_id: UUID,
    current_user: User,
    name: str | None,
    description: str | None,
    icon_key: str | None,
    description_provided: bool,
) -> GroupAccess:
    row = session.execute(
        select(Group, GroupMember)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            GroupMember.user_id == current_user.id,
            GroupMember.role == GroupRole.OWNER,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
        .with_for_update(of=Group)
    ).one_or_none()
    if row is None:
        raise GroupOwnerAccessRequiredError

    group, membership = row
    if name is not None:
        group.name = name.strip()
    if description_provided:
        group.description = description
    if icon_key is not None:
        group.icon_key = icon_key

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise GroupUpdateError from exc
    session.refresh(group)
    return GroupAccess(group=group, membership=membership)


def list_active_groups(session: Session, *, user_id: UUID) -> list[GroupAccess]:
    rows = session.execute(
        select(Group, GroupMember)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
        .order_by(Group.created_at.desc(), Group.id)
    ).all()
    return [GroupAccess(group=group, membership=membership) for group, membership in rows]


def get_group_details(
    session: Session,
    *,
    group_id: UUID,
    user_id: UUID,
) -> GroupDetails | None:
    row = session.execute(
        select(Group, GroupMember)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    ).one_or_none()
    if row is None:
        return None

    group, current_membership = row
    members = list(
        session.scalars(
            select(GroupMember)
            .options(joinedload(GroupMember.user))
            .where(
                GroupMember.group_id == group_id,
                GroupMember.status == MembershipStatus.ACTIVE,
            )
            .order_by(GroupMember.joined_at, GroupMember.id)
        )
    )
    return GroupDetails(
        access=GroupAccess(group=group, membership=current_membership),
        members=members,
    )

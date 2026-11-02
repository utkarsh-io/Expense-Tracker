from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.enums import GroupRole, MembershipStatus
from app.models.group import Group, GroupMember
from app.models.user import User


class MembershipAccessRequiredError(ValueError):
    pass


class MembershipNotFoundError(ValueError):
    pass


class MembershipConflictError(ValueError):
    pass


def leave_group(
    session: Session,
    *,
    group_id: UUID,
    current_user: User,
) -> None:
    _, membership = _get_active_access_for_update(
        session,
        group_id=group_id,
        user_id=current_user.id,
    )
    if membership.role == GroupRole.OWNER:
        raise MembershipConflictError("Transfer ownership before leaving the group.")

    membership.status = MembershipStatus.LEFT
    membership.left_at = datetime.now(UTC)
    session.commit()


def remove_group_member(
    session: Session,
    *,
    group_id: UUID,
    target_user_id: UUID,
    current_user: User,
) -> None:
    _, owner_membership = _get_active_owner_for_update(
        session,
        group_id=group_id,
        user_id=current_user.id,
    )
    if target_user_id == current_user.id or owner_membership.user_id == target_user_id:
        raise MembershipConflictError("The active owner cannot be removed.")

    target = session.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == target_user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    if target is None:
        raise MembershipNotFoundError

    target.status = MembershipStatus.REMOVED
    target.left_at = datetime.now(UTC)
    session.commit()


def transfer_group_ownership(
    session: Session,
    *,
    group_id: UUID,
    target_user_id: UUID,
    current_user: User,
) -> tuple[UUID, UUID]:
    _, current_owner = _get_active_owner_for_update(
        session,
        group_id=group_id,
        user_id=current_user.id,
    )
    if target_user_id == current_user.id:
        raise MembershipConflictError("The user is already the group owner.")

    target = session.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == target_user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    if target is None:
        raise MembershipNotFoundError

    current_owner.role = GroupRole.MEMBER
    session.flush()
    target.role = GroupRole.OWNER
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise MembershipConflictError("Ownership could not be transferred.") from exc
    return current_owner.user_id, target.user_id


def _get_active_access_for_update(
    session: Session,
    *,
    group_id: UUID,
    user_id: UUID,
) -> tuple[Group, GroupMember]:
    row = session.execute(
        select(Group, GroupMember)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
        .with_for_update(of=Group)
    ).one_or_none()
    if row is None:
        raise MembershipAccessRequiredError
    return row


def _get_active_owner_for_update(
    session: Session,
    *,
    group_id: UUID,
    user_id: UUID,
) -> tuple[Group, GroupMember]:
    group, membership = _get_active_access_for_update(
        session,
        group_id=group_id,
        user_id=user_id,
    )
    if membership.role != GroupRole.OWNER:
        raise MembershipAccessRequiredError
    return group, membership

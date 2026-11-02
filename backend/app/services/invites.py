from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models.enums import GroupRole, MembershipStatus
from app.models.group import Group, GroupMember
from app.models.group_invite import GroupInvite
from app.models.user import User
from app.security.invite_tokens import generate_invite_token, hash_invite_token


class OwnerAccessRequiredError(ValueError):
    pass


class InviteCreationError(ValueError):
    pass


class InviteUnavailableError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class CreatedInvite:
    invite: GroupInvite
    raw_token: str


@dataclass(frozen=True, slots=True)
class InvitePreview:
    invite: GroupInvite
    group: Group


@dataclass(frozen=True, slots=True)
class JoinedGroup:
    group: Group
    membership: GroupMember
    joined: bool


def create_invite(
    session: Session,
    *,
    group_id: UUID,
    current_user: User,
    expires_in_days: int,
) -> CreatedInvite:
    if not _is_active_owner(session, group_id=group_id, user_id=current_user.id):
        raise OwnerAccessRequiredError

    for _ in range(3):
        raw_token = generate_invite_token()
        invite = GroupInvite(
            group_id=group_id,
            token_hash=hash_invite_token(raw_token),
            created_by_user_id=current_user.id,
            expires_at=datetime.now(UTC) + timedelta(days=expires_in_days),
        )
        session.add(invite)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            continue

        session.refresh(invite)
        return CreatedInvite(invite=invite, raw_token=raw_token)

    raise InviteCreationError


def revoke_invite(
    session: Session,
    *,
    group_id: UUID,
    invite_id: UUID,
    current_user: User,
) -> None:
    invite = session.scalar(
        select(GroupInvite)
        .join(GroupMember, GroupMember.group_id == GroupInvite.group_id)
        .where(
            GroupInvite.id == invite_id,
            GroupInvite.group_id == group_id,
            GroupMember.user_id == current_user.id,
            GroupMember.role == GroupRole.OWNER,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    if invite is None:
        raise OwnerAccessRequiredError

    if invite.revoked_at is None:
        invite.revoked_at = datetime.now(UTC)
        session.commit()


def preview_invite(session: Session, *, raw_token: str) -> InvitePreview:
    invite = session.scalar(
        select(GroupInvite)
        .options(joinedload(GroupInvite.group))
        .where(
            GroupInvite.token_hash == hash_invite_token(raw_token),
            GroupInvite.revoked_at.is_(None),
            GroupInvite.expires_at > datetime.now(UTC),
        )
    )
    if invite is None:
        raise InviteUnavailableError
    return InvitePreview(invite=invite, group=invite.group)


def join_group_from_invite(
    session: Session,
    *,
    raw_token: str,
    current_user: User,
) -> JoinedGroup:
    now = datetime.now(UTC)
    invite = session.scalar(
        select(GroupInvite)
        .where(
            GroupInvite.token_hash == hash_invite_token(raw_token),
            GroupInvite.revoked_at.is_(None),
            GroupInvite.expires_at > now,
        )
        .with_for_update()
    )
    if invite is None:
        raise InviteUnavailableError

    group = session.get(Group, invite.group_id)
    if group is None:
        raise InviteUnavailableError

    membership = session.scalar(
        select(GroupMember)
        .where(
            GroupMember.group_id == group.id,
            GroupMember.user_id == current_user.id,
        )
        .with_for_update()
    )

    joined = False
    if membership is None:
        membership = GroupMember(
            group_id=group.id,
            user_id=current_user.id,
            role=GroupRole.MEMBER,
            status=MembershipStatus.ACTIVE,
        )
        session.add(membership)
        joined = True
    elif membership.status != MembershipStatus.ACTIVE:
        membership.role = GroupRole.MEMBER
        membership.status = MembershipStatus.ACTIVE
        membership.left_at = None
        joined = True

    session.commit()
    session.refresh(membership)
    return JoinedGroup(group=group, membership=membership, joined=joined)


def _is_active_owner(session: Session, *, group_id: UUID, user_id: UUID) -> bool:
    membership_id = session.scalar(
        select(GroupMember.id).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.role == GroupRole.OWNER,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    return membership_id is not None

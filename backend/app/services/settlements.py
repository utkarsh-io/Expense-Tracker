from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.enums import GroupRole, MembershipStatus
from app.models.group import Group, GroupMember
from app.models.settlement import Settlement
from app.models.user import User
from app.services.balances import get_group_balances


class SettlementAccessRequiredError(ValueError):
    pass


class SettlementForbiddenError(ValueError):
    pass


class SettlementInvalidError(ValueError):
    pass


class SettlementCreationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class SettlementHistory:
    group: Group
    settlements: list[Settlement]


def create_settlement(
    session: Session,
    *,
    group_id: UUID,
    current_user: User,
    paid_by_user_id: UUID,
    received_by_user_id: UUID,
    amount_minor: int,
    settlement_date: date,
    note: str | None,
) -> tuple[Group, Settlement]:
    row = session.execute(
        select(Group, GroupMember)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            GroupMember.user_id == current_user.id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
        .with_for_update(of=Group)
    ).one_or_none()
    if row is None:
        raise SettlementAccessRequiredError
    group, current_membership = row

    if current_user.id != paid_by_user_id and current_membership.role != GroupRole.OWNER:
        raise SettlementForbiddenError
    if paid_by_user_id == received_by_user_id:
        raise SettlementInvalidError

    balances = get_group_balances(session, group_id=group_id, user_id=current_user.id)
    balances_by_user_id = {
        balance.membership.user_id: balance.net_balance_minor for balance in balances.balances
    }
    payer_balance = balances_by_user_id.get(paid_by_user_id)
    receiver_balance = balances_by_user_id.get(received_by_user_id)
    if payer_balance is None or receiver_balance is None:
        raise SettlementInvalidError
    maximum_payment = min(-payer_balance, receiver_balance)
    if payer_balance >= 0 or receiver_balance <= 0 or amount_minor > maximum_payment:
        raise SettlementInvalidError

    settlement = Settlement(
        group_id=group_id,
        paid_by_user_id=paid_by_user_id,
        received_by_user_id=received_by_user_id,
        created_by_user_id=current_user.id,
        amount_minor=amount_minor,
        settlement_date=settlement_date,
        note=note,
    )
    session.add(settlement)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise SettlementCreationError from exc
    session.refresh(settlement)
    return group, settlement


def list_settlements(
    session: Session,
    *,
    group_id: UUID,
    user_id: UUID,
) -> SettlementHistory:
    group = session.scalar(
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    if group is None:
        raise SettlementAccessRequiredError

    settlements = list(
        session.scalars(
            select(Settlement)
            .where(Settlement.group_id == group_id)
            .order_by(
                Settlement.settlement_date.desc(),
                Settlement.created_at.desc(),
                Settlement.id.desc(),
            )
        )
    )
    return SettlementHistory(group=group, settlements=settlements)


def get_settlement(
    session: Session, *, group_id: UUID, settlement_id: UUID, user_id: UUID
) -> tuple[Group, Settlement]:
    row = session.execute(
        select(Group, Settlement)
        .join(Settlement, Settlement.group_id == Group.id)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            Settlement.id == settlement_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    ).one_or_none()
    if row is None:
        raise SettlementAccessRequiredError
    return row


def delete_settlement(
    session: Session,
    *,
    group_id: UUID,
    settlement_id: UUID,
    current_user: User,
) -> None:
    row = session.execute(
        select(Settlement, GroupMember)
        .join(Group, Group.id == Settlement.group_id)
        .join(GroupMember, GroupMember.group_id == Settlement.group_id)
        .where(
            Settlement.id == settlement_id,
            Settlement.group_id == group_id,
            GroupMember.user_id == current_user.id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
        .with_for_update(of=Group)
    ).one_or_none()
    if row is None:
        raise SettlementAccessRequiredError

    settlement, membership = row
    if settlement.created_by_user_id != current_user.id and membership.role != GroupRole.OWNER:
        raise SettlementForbiddenError

    session.delete(settlement)
    session.commit()

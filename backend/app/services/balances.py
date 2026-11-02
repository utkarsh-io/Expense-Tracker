from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.domain.balances import ExpenseEntry, calculate_balances
from app.models.enums import MembershipStatus
from app.models.expense import Expense
from app.models.group import Group, GroupMember
from app.models.settlement import Settlement


class BalanceAccessRequiredError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class MemberBalance:
    membership: GroupMember
    total_paid_minor: int
    total_owed_minor: int
    total_received_income_minor: int
    total_income_share_minor: int
    total_settled_out_minor: int
    total_settled_in_minor: int
    net_balance_minor: int


@dataclass(frozen=True, slots=True)
class GroupBalances:
    group: Group
    balances: list[MemberBalance]


def get_group_balances(
    session: Session,
    *,
    group_id: UUID,
    user_id: UUID,
) -> GroupBalances:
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
        raise BalanceAccessRequiredError

    memberships = list(
        session.scalars(
            select(GroupMember)
            .options(joinedload(GroupMember.user))
            .where(GroupMember.group_id == group_id)
            .order_by(GroupMember.joined_at, GroupMember.id)
        )
    )
    expenses = list(
        session.scalars(
            select(Expense)
            .options(selectinload(Expense.splits))
            .where(Expense.group_id == group_id)
            .order_by(Expense.id)
        )
    )
    settlements = list(
        session.scalars(
            select(Settlement).where(Settlement.group_id == group_id).order_by(Settlement.id)
        )
    )

    paid_totals = {membership.user_id: 0 for membership in memberships}
    owed_totals = {membership.user_id: 0 for membership in memberships}
    received_income_totals = {membership.user_id: 0 for membership in memberships}
    income_share_totals = {membership.user_id: 0 for membership in memberships}
    settled_out_totals = {membership.user_id: 0 for membership in memberships}
    settled_in_totals = {membership.user_id: 0 for membership in memberships}
    entries: list[ExpenseEntry] = []
    for expense in expenses:
        if expense.transaction_type == "income":
            received_income_totals[expense.paid_by_user_id] = (
                received_income_totals.get(expense.paid_by_user_id, 0) + expense.amount_minor
            )
        else:
            paid_totals[expense.paid_by_user_id] = (
                paid_totals.get(expense.paid_by_user_id, 0) + expense.amount_minor
            )
        shares = {str(split.user_id): split.amount_minor for split in expense.splits}
        for split in expense.splits:
            if expense.transaction_type == "income":
                income_share_totals[split.user_id] = (
                    income_share_totals.get(split.user_id, 0) + split.amount_minor
                )
            else:
                owed_totals[split.user_id] = owed_totals.get(split.user_id, 0) + split.amount_minor
        entries.append(
            ExpenseEntry(
                amount_minor=expense.amount_minor,
                paid_by_member_id=str(expense.paid_by_user_id),
                shares=shares,
                transaction_type=expense.transaction_type,
            )
        )

    net_balances = calculate_balances(entries)
    for settlement in settlements:
        settled_out_totals[settlement.paid_by_user_id] = (
            settled_out_totals.get(settlement.paid_by_user_id, 0) + settlement.amount_minor
        )
        settled_in_totals[settlement.received_by_user_id] = (
            settled_in_totals.get(settlement.received_by_user_id, 0) + settlement.amount_minor
        )
        payer_id = str(settlement.paid_by_user_id)
        receiver_id = str(settlement.received_by_user_id)
        net_balances[payer_id] = net_balances.get(payer_id, 0) + settlement.amount_minor
        net_balances[receiver_id] = net_balances.get(receiver_id, 0) - settlement.amount_minor

    return GroupBalances(
        group=group,
        balances=[
            MemberBalance(
                membership=membership,
                total_paid_minor=paid_totals.get(membership.user_id, 0),
                total_owed_minor=owed_totals.get(membership.user_id, 0),
                total_received_income_minor=received_income_totals.get(membership.user_id, 0),
                total_income_share_minor=income_share_totals.get(membership.user_id, 0),
                total_settled_out_minor=settled_out_totals.get(membership.user_id, 0),
                total_settled_in_minor=settled_in_totals.get(membership.user_id, 0),
                net_balance_minor=net_balances.get(str(membership.user_id), 0),
            )
            for membership in memberships
        ],
    )

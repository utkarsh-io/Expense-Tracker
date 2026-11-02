from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import ExpenseCategory, MembershipStatus, TransactionType
from app.models.expense import Expense
from app.models.group import Group, GroupMember
from app.services.balances import BalanceAccessRequiredError, get_group_balances


@dataclass(frozen=True, slots=True)
class CurrentUserSummary:
    paid_minor: int
    share_minor: int
    received_income_minor: int
    income_share_minor: int
    net_balance_minor: int


@dataclass(frozen=True, slots=True)
class CategoryTotal:
    category: ExpenseCategory
    amount_minor: int


@dataclass(frozen=True, slots=True)
class GroupSummary:
    group: Group
    expense_count: int
    total_expenses_minor: int
    income_count: int
    total_income_minor: int
    member_count: int
    current_user: CurrentUserSummary
    category_totals: list[CategoryTotal]


def get_group_summary(
    session: Session,
    *,
    group_id: UUID,
    user_id: UUID,
) -> GroupSummary:
    balances = get_group_balances(session, group_id=group_id, user_id=user_id)
    current_user_balance = next(
        (balance for balance in balances.balances if balance.membership.user_id == user_id),
        None,
    )
    if current_user_balance is None:
        raise BalanceAccessRequiredError

    expense_count, total_expenses_minor = session.execute(
        select(
            func.count(Expense.id),
            func.coalesce(func.sum(Expense.amount_minor), 0),
        ).where(
            Expense.group_id == group_id,
            Expense.transaction_type == TransactionType.EXPENSE.value,
        )
    ).one()
    income_count, total_income_minor = session.execute(
        select(
            func.count(Expense.id),
            func.coalesce(func.sum(Expense.amount_minor), 0),
        ).where(
            Expense.group_id == group_id,
            Expense.transaction_type == TransactionType.INCOME.value,
        )
    ).one()
    member_count = session.scalar(
        select(func.count(GroupMember.id)).where(
            GroupMember.group_id == group_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    category_rows = session.execute(
        select(Expense.category, func.sum(Expense.amount_minor).label("amount_minor"))
        .where(
            Expense.group_id == group_id,
            Expense.transaction_type == TransactionType.EXPENSE.value,
        )
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount_minor).desc(), Expense.category)
    )

    return GroupSummary(
        group=balances.group,
        expense_count=int(expense_count),
        total_expenses_minor=int(total_expenses_minor),
        income_count=int(income_count),
        total_income_minor=int(total_income_minor),
        member_count=int(member_count or 0),
        current_user=CurrentUserSummary(
            paid_minor=current_user_balance.total_paid_minor,
            share_minor=current_user_balance.total_owed_minor,
            received_income_minor=current_user_balance.total_received_income_minor,
            income_share_minor=current_user_balance.total_income_share_minor,
            net_balance_minor=current_user_balance.net_balance_minor,
        ),
        category_totals=[
            CategoryTotal(
                category=ExpenseCategory(category),
                amount_minor=int(amount_minor),
            )
            for category, amount_minor in category_rows
        ],
    )

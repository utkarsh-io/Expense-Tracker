from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.domain.exceptions import SplitError
from app.domain.splitting import split_by_weights, split_equally, validate_exact_split
from app.models.enums import ExpenseCategory, GroupRole, MembershipStatus, TransactionType
from app.models.expense import Expense, ExpenseSplit
from app.models.group import Group, GroupMember
from app.models.user import User


class ExpenseAccessRequiredError(ValueError):
    pass


class ExpenseMembersInvalidError(ValueError):
    pass


class ExpenseSplitInvalidError(ValueError):
    pass


class ExpenseCreationError(ValueError):
    pass


class ExpenseNotFoundError(ValueError):
    pass


class ExpenseModificationForbiddenError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class SplitCalculation:
    split_type: str
    amounts: dict[UUID, int]
    input_values: dict[UUID, int]


def create_expense(
    session: Session,
    *,
    group_id: UUID,
    current_user: User,
    description: str,
    transaction_type: TransactionType,
    category: ExpenseCategory,
    amount_minor: int,
    paid_by_user_id: UUID,
    expense_date: date,
    equal_user_ids: Sequence[UUID] | None = None,
    exact_shares: Mapping[UUID, int] | None = None,
    percentage_weights: Mapping[UUID, int] | None = None,
    share_weights: Mapping[UUID, int] | None = None,
) -> Expense:
    group = session.scalar(
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            GroupMember.user_id == current_user.id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    if group is None:
        raise ExpenseAccessRequiredError

    calculation = _calculate_split(
        amount_minor=amount_minor,
        equal_user_ids=equal_user_ids,
        exact_shares=exact_shares,
        percentage_weights=percentage_weights,
        share_weights=share_weights,
    )
    shares = calculation.amounts
    required_user_ids = set(shares) | {paid_by_user_id}
    active_user_ids = set(
        session.scalars(
            select(GroupMember.user_id).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id.in_(required_user_ids),
                GroupMember.status == MembershipStatus.ACTIVE,
            )
        )
    )
    if active_user_ids != required_user_ids:
        raise ExpenseMembersInvalidError

    expense = Expense(
        group_id=group.id,
        paid_by_user_id=paid_by_user_id,
        created_by_user_id=current_user.id,
        description=description.strip(),
        transaction_type=transaction_type.value,
        category=category.value,
        amount_minor=amount_minor,
        currency_code=group.currency_code,
        expense_date=expense_date,
        split_type=calculation.split_type,
        splits=[
            ExpenseSplit(
                user_id=user_id,
                amount_minor=share,
                split_value=calculation.input_values[user_id],
            )
            for user_id, share in shares.items()
        ],
    )
    session.add(expense)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ExpenseCreationError from exc

    session.refresh(expense)
    return expense


def list_group_expenses(
    session: Session,
    *,
    group_id: UUID,
    user_id: UUID,
    limit: int,
    offset: int,
    search: str | None = None,
    category: ExpenseCategory | None = None,
) -> list[Expense]:
    if not _has_active_group_access(session, group_id=group_id, user_id=user_id):
        raise ExpenseAccessRequiredError

    # Materialize due schedules whenever the group ledger is opened. The database-level
    # occurrence key keeps this safe if multiple clients open it at the same time.
    from app.services.recurring import process_due_recurring_transactions

    process_due_recurring_transactions(session, group_id=group_id, user_id=user_id)

    statement = (
        select(Expense).options(selectinload(Expense.splits)).where(Expense.group_id == group_id)
    )
    if search is not None and (normalized_search := search.strip()):
        escaped_search = (
            normalized_search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        pattern = f"%{escaped_search}%"
        statement = statement.where(
            or_(
                Expense.description.ilike(pattern, escape="\\"),
                Expense.category.ilike(pattern, escape="\\"),
            )
        )
    if category is not None:
        statement = statement.where(Expense.category == category.value)

    statement = (
        statement.order_by(
            Expense.expense_date.desc(),
            Expense.created_at.desc(),
            Expense.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return list(session.scalars(statement))


def get_group_expense(
    session: Session,
    *,
    group_id: UUID,
    expense_id: UUID,
    user_id: UUID,
) -> Expense:
    if not _has_active_group_access(session, group_id=group_id, user_id=user_id):
        raise ExpenseAccessRequiredError

    expense = session.scalar(
        select(Expense)
        .options(selectinload(Expense.splits))
        .where(
            Expense.id == expense_id,
            Expense.group_id == group_id,
        )
    )
    if expense is None:
        raise ExpenseNotFoundError
    return expense


def update_expense(
    session: Session,
    *,
    group_id: UUID,
    expense_id: UUID,
    current_user: User,
    description: str | None = None,
    transaction_type: TransactionType | None = None,
    category: ExpenseCategory | None = None,
    amount_minor: int | None = None,
    paid_by_user_id: UUID | None = None,
    expense_date: date | None = None,
    equal_user_ids: Sequence[UUID] | None = None,
    exact_shares: Mapping[UUID, int] | None = None,
    percentage_weights: Mapping[UUID, int] | None = None,
    share_weights: Mapping[UUID, int] | None = None,
    split_provided: bool = False,
) -> Expense:
    expense, membership = _get_expense_for_modification(
        session,
        group_id=group_id,
        expense_id=expense_id,
        user_id=current_user.id,
    )
    _ensure_can_modify(expense, membership, user_id=current_user.id)

    updated_amount = amount_minor if amount_minor is not None else expense.amount_minor
    updated_payer_id = paid_by_user_id or expense.paid_by_user_id
    shares: dict[UUID, int] | None = None
    calculation: SplitCalculation | None = None
    if split_provided:
        calculation = _calculate_split(
            amount_minor=updated_amount,
            equal_user_ids=equal_user_ids,
            exact_shares=exact_shares,
            percentage_weights=percentage_weights,
            share_weights=share_weights,
        )
        shares = calculation.amounts
    elif amount_minor is not None:
        shares = {split.user_id: split.amount_minor for split in expense.splits}
        try:
            validate_exact_split(
                updated_amount,
                {str(user_id): share for user_id, share in shares.items()},
            )
        except SplitError as exc:
            raise ExpenseSplitInvalidError from exc

    financial_fields_changed = (
        split_provided or paid_by_user_id is not None or transaction_type is not None
    )
    if financial_fields_changed:
        participant_ids = (
            set(shares) if shares is not None else {split.user_id for split in expense.splits}
        )
        _ensure_active_members(
            session,
            group_id=group_id,
            user_ids=participant_ids | {updated_payer_id},
        )

    if description is not None:
        expense.description = description.strip()
    if transaction_type is not None:
        expense.transaction_type = transaction_type.value
    if category is not None:
        expense.category = category.value
    if amount_minor is not None:
        expense.amount_minor = amount_minor
    if paid_by_user_id is not None:
        expense.paid_by_user_id = paid_by_user_id
    if expense_date is not None:
        expense.expense_date = expense_date
    if split_provided:
        assert shares is not None
        assert calculation is not None
        expense.split_type = calculation.split_type
        expense.splits.clear()
        session.flush()
        expense.splits.extend(
            ExpenseSplit(
                user_id=user_id,
                amount_minor=share,
                split_value=calculation.input_values[user_id],
            )
            for user_id, share in shares.items()
        )

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ExpenseCreationError from exc
    session.refresh(expense)
    return expense


def delete_expense(
    session: Session,
    *,
    group_id: UUID,
    expense_id: UUID,
    current_user: User,
) -> None:
    expense, membership = _get_expense_for_modification(
        session,
        group_id=group_id,
        expense_id=expense_id,
        user_id=current_user.id,
    )
    _ensure_can_modify(expense, membership, user_id=current_user.id)
    session.delete(expense)
    session.commit()


def _get_expense_for_modification(
    session: Session,
    *,
    group_id: UUID,
    expense_id: UUID,
    user_id: UUID,
) -> tuple[Expense, GroupMember]:
    row = session.execute(
        select(Expense, GroupMember)
        .join(GroupMember, GroupMember.group_id == Expense.group_id)
        .options(selectinload(Expense.splits))
        .where(
            Expense.id == expense_id,
            Expense.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    ).one_or_none()
    if row is None:
        raise ExpenseNotFoundError
    return row


def _ensure_can_modify(expense: Expense, membership: GroupMember, *, user_id: UUID) -> None:
    if expense.created_by_user_id != user_id and membership.role != GroupRole.OWNER:
        raise ExpenseModificationForbiddenError


def _ensure_active_members(
    session: Session,
    *,
    group_id: UUID,
    user_ids: set[UUID],
) -> None:
    active_user_ids = set(
        session.scalars(
            select(GroupMember.user_id).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id.in_(user_ids),
                GroupMember.status == MembershipStatus.ACTIVE,
            )
        )
    )
    if active_user_ids != user_ids:
        raise ExpenseMembersInvalidError


def _has_active_group_access(session: Session, *, group_id: UUID, user_id: UUID) -> bool:
    membership_id = session.scalar(
        select(GroupMember.id).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    return membership_id is not None


def _calculate_split(
    *,
    amount_minor: int,
    equal_user_ids: Sequence[UUID] | None,
    exact_shares: Mapping[UUID, int] | None,
    percentage_weights: Mapping[UUID, int] | None,
    share_weights: Mapping[UUID, int] | None,
) -> SplitCalculation:
    strategies = (equal_user_ids, exact_shares, percentage_weights, share_weights)
    if sum(strategy is not None for strategy in strategies) != 1:
        raise ExpenseSplitInvalidError

    try:
        if equal_user_ids is not None:
            string_ids = [str(user_id) for user_id in equal_user_ids]
            calculated = split_equally(amount_minor, string_ids)
            amounts = {UUID(user_id): share for user_id, share in calculated.items()}
            return SplitCalculation(
                split_type="equal",
                amounts=amounts,
                input_values={user_id: 1 for user_id in amounts},
            )

        if exact_shares is not None:
            string_shares = {str(user_id): share for user_id, share in exact_shares.items()}
            validate_exact_split(amount_minor, string_shares)
            return SplitCalculation(
                split_type="exact",
                amounts=dict(exact_shares),
                input_values=dict(exact_shares),
            )

        weights = percentage_weights if percentage_weights is not None else share_weights
        assert weights is not None
        calculated = split_by_weights(
            amount_minor,
            {str(user_id): weight for user_id, weight in weights.items()},
        )
        return SplitCalculation(
            split_type="percentage" if percentage_weights is not None else "shares",
            amounts={UUID(user_id): share for user_id, share in calculated.items()},
            input_values=dict(weights),
        )
    except SplitError as exc:
        raise ExpenseSplitInvalidError from exc

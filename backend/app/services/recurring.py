from datetime import date
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.recurrence import next_occurrence
from app.models.enums import GroupRole, MembershipStatus, RecurrenceFrequency, RecurringStatus
from app.models.expense import Expense, ExpenseSplit
from app.models.group import Group, GroupMember
from app.models.recurring import RecurringTransaction
from app.models.user import User
from app.schemas.expenses import (
    EqualSplitRequest,
    ExactSplitRequest,
    ExpenseSplitRequest,
    PercentageSplitRequest,
    SharesSplitRequest,
)
from app.schemas.recurring import (
    RecurringTransactionCreateRequest,
    RecurringTransactionUpdateRequest,
)
from app.services.expenses import (
    ExpenseMembersInvalidError,
    ExpenseSplitInvalidError,
    _calculate_split,
)

_split_adapter = TypeAdapter(ExpenseSplitRequest)


class RecurringAccessRequiredError(ValueError):
    pass


class RecurringNotFoundError(ValueError):
    pass


class RecurringModificationForbiddenError(ValueError):
    pass


class RecurringCreationError(ValueError):
    pass


def create_recurring_transaction(
    session: Session,
    *,
    group_id: UUID,
    current_user: User,
    request: RecurringTransactionCreateRequest,
) -> RecurringTransaction:
    group = _accessible_group(session, group_id=group_id, user_id=current_user.id)
    if group is None:
        raise RecurringAccessRequiredError

    split = _calculate_request_split(request.amount_minor, request.split)
    _ensure_active_members(
        session,
        group_id=group_id,
        user_ids=set(split.amounts) | {request.paid_by_user_id},
    )
    rule = RecurringTransaction(
        group_id=group_id,
        created_by_user_id=current_user.id,
        paid_by_user_id=request.paid_by_user_id,
        description=request.description,
        transaction_type=request.transaction_type.value,
        category=request.category.value,
        amount_minor=request.amount_minor,
        currency_code=group.currency_code,
        split_type=split.split_type,
        split_config=request.split.model_dump(mode="json"),
        frequency=request.frequency.value,
        interval_count=request.interval_count,
        start_date=request.start_date,
        next_due_date=request.start_date,
        end_date=request.end_date,
        status=RecurringStatus.ACTIVE.value,
    )
    session.add(rule)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise RecurringCreationError from exc
    session.refresh(rule)
    process_recurring_rule(session, rule_id=rule.id, through_date=date.today())
    session.refresh(rule)
    return rule


def list_recurring_transactions(
    session: Session, *, group_id: UUID, user_id: UUID
) -> list[RecurringTransaction]:
    if _accessible_group(session, group_id=group_id, user_id=user_id) is None:
        raise RecurringAccessRequiredError
    return list(
        session.scalars(
            select(RecurringTransaction)
            .where(
                RecurringTransaction.group_id == group_id,
                RecurringTransaction.status != RecurringStatus.ARCHIVED.value,
            )
            .order_by(RecurringTransaction.created_at.desc())
        )
    )


def get_recurring_transaction(
    session: Session, *, group_id: UUID, rule_id: UUID, user_id: UUID
) -> RecurringTransaction:
    if _accessible_group(session, group_id=group_id, user_id=user_id) is None:
        raise RecurringNotFoundError
    rule = session.scalar(
        select(RecurringTransaction).where(
            RecurringTransaction.id == rule_id,
            RecurringTransaction.group_id == group_id,
            RecurringTransaction.status != RecurringStatus.ARCHIVED.value,
        )
    )
    if rule is None:
        raise RecurringNotFoundError
    return rule


def list_recurring_occurrences(
    session: Session, *, group_id: UUID, rule_id: UUID, user_id: UUID
) -> list[Expense]:
    get_recurring_transaction(session, group_id=group_id, rule_id=rule_id, user_id=user_id)
    return list(
        session.scalars(
            select(Expense)
            .where(Expense.group_id == group_id, Expense.recurring_rule_id == rule_id)
            .order_by(Expense.recurrence_date.desc(), Expense.id.desc())
            .limit(20)
        )
    )


def update_recurring_transaction(
    session: Session,
    *,
    group_id: UUID,
    rule_id: UUID,
    current_user: User,
    request: RecurringTransactionUpdateRequest,
) -> RecurringTransaction:
    rule = _manageable_rule(
        session, group_id=group_id, rule_id=rule_id, user_id=current_user.id
    )
    if request.end_date is not None and request.end_date < rule.start_date:
        raise RecurringCreationError("End date cannot be before the original start date.")
    calculation = _calculate_request_split(request.amount_minor, request.split)
    _ensure_active_members(
        session,
        group_id=group_id,
        user_ids=set(calculation.amounts) | {request.paid_by_user_id},
    )
    rule.description = request.description
    rule.category = request.category.value
    rule.amount_minor = request.amount_minor
    rule.paid_by_user_id = request.paid_by_user_id
    rule.split_type = calculation.split_type
    rule.split_config = request.split.model_dump(mode="json")
    rule.frequency = request.frequency.value
    rule.interval_count = request.interval_count
    rule.end_date = request.end_date
    rule.next_due_date = (
        next_occurrence(
            rule.last_generated_date,
            start_date=rule.start_date,
            frequency=request.frequency,
            interval_count=request.interval_count,
        )
        if rule.last_generated_date is not None
        else rule.start_date
    )
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise RecurringCreationError("The schedule could not be updated.") from exc
    session.refresh(rule)
    return rule


def set_recurring_status(
    session: Session,
    *,
    group_id: UUID,
    rule_id: UUID,
    current_user: User,
    new_status: RecurringStatus,
) -> RecurringTransaction:
    rule = _manageable_rule(
        session, group_id=group_id, rule_id=rule_id, user_id=current_user.id
    )
    rule.status = new_status.value
    session.commit()
    if new_status == RecurringStatus.ACTIVE:
        process_recurring_rule(session, rule_id=rule.id, through_date=date.today())
    session.refresh(rule)
    return rule


def archive_recurring_transaction(
    session: Session, *, group_id: UUID, rule_id: UUID, current_user: User
) -> None:
    rule = _manageable_rule(
        session, group_id=group_id, rule_id=rule_id, user_id=current_user.id
    )
    rule.status = RecurringStatus.ARCHIVED.value
    session.commit()


def process_due_recurring_transactions(
    session: Session, *, group_id: UUID, user_id: UUID, through_date: date | None = None
) -> int:
    if _accessible_group(session, group_id=group_id, user_id=user_id) is None:
        raise RecurringAccessRequiredError
    target_date = through_date or date.today()
    rule_ids = list(
        session.scalars(
            select(RecurringTransaction.id).where(
                RecurringTransaction.group_id == group_id,
                RecurringTransaction.status == RecurringStatus.ACTIVE.value,
                RecurringTransaction.next_due_date <= target_date,
            )
        )
    )
    return sum(
        process_recurring_rule(session, rule_id=rule_id, through_date=target_date)
        for rule_id in rule_ids
    )


def process_recurring_rule(session: Session, *, rule_id: UUID, through_date: date) -> int:
    rule = session.scalar(
        select(RecurringTransaction)
        .where(RecurringTransaction.id == rule_id)
        .with_for_update()
    )
    if rule is None or rule.status != RecurringStatus.ACTIVE.value:
        session.rollback()
        return 0

    generated = 0
    for _ in range(100):
        occurrence_date = rule.next_due_date
        if occurrence_date > through_date or (
            rule.end_date is not None and occurrence_date > rule.end_date
        ):
            break

        calculation = _calculate_request_split(
            rule.amount_minor, _split_adapter.validate_python(rule.split_config)
        )
        try:
            _ensure_active_members(
                session,
                group_id=rule.group_id,
                user_ids=set(calculation.amounts) | {rule.paid_by_user_id},
            )
        except ExpenseMembersInvalidError:
            rule.status = RecurringStatus.PAUSED.value
            break

        existing = session.scalar(
            select(Expense.id).where(
                Expense.recurring_rule_id == rule.id,
                Expense.recurrence_date == occurrence_date,
            )
        )
        if existing is None:
            session.add(
                Expense(
                    group_id=rule.group_id,
                    paid_by_user_id=rule.paid_by_user_id,
                    created_by_user_id=rule.created_by_user_id,
                    description=rule.description,
                    transaction_type=rule.transaction_type,
                    category=rule.category,
                    amount_minor=rule.amount_minor,
                    currency_code=rule.currency_code,
                    expense_date=occurrence_date,
                    split_type=calculation.split_type,
                    recurring_rule_id=rule.id,
                    recurrence_date=occurrence_date,
                    splits=[
                        ExpenseSplit(
                            user_id=member_id,
                            amount_minor=amount,
                            split_value=calculation.input_values[member_id],
                        )
                        for member_id, amount in calculation.amounts.items()
                    ],
                )
            )
            generated += 1
        rule.last_generated_date = occurrence_date
        rule.next_due_date = next_occurrence(
            occurrence_date,
            start_date=rule.start_date,
            frequency=RecurrenceFrequency(rule.frequency),
            interval_count=rule.interval_count,
        )

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        # Another worker generated the same occurrence. A retry advances from the stored row.
        return process_recurring_rule(session, rule_id=rule_id, through_date=through_date)
    return generated


def _manageable_rule(
    session: Session, *, group_id: UUID, rule_id: UUID, user_id: UUID
) -> RecurringTransaction:
    row = session.execute(
        select(RecurringTransaction, GroupMember)
        .join(GroupMember, GroupMember.group_id == RecurringTransaction.group_id)
        .where(
            RecurringTransaction.id == rule_id,
            RecurringTransaction.group_id == group_id,
            RecurringTransaction.status != RecurringStatus.ARCHIVED.value,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    ).one_or_none()
    if row is None:
        raise RecurringNotFoundError
    rule, membership = row
    if rule.created_by_user_id != user_id and membership.role != GroupRole.OWNER:
        raise RecurringModificationForbiddenError
    return rule


def _accessible_group(session: Session, *, group_id: UUID, user_id: UUID) -> Group | None:
    return session.scalar(
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            Group.id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )


def _ensure_active_members(session: Session, *, group_id: UUID, user_ids: set[UUID]) -> None:
    active = set(
        session.scalars(
            select(GroupMember.user_id).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id.in_(user_ids),
                GroupMember.status == MembershipStatus.ACTIVE,
            )
        )
    )
    if active != user_ids:
        raise ExpenseMembersInvalidError


def _calculate_request_split(amount_minor: int, split: ExpenseSplitRequest):
    if isinstance(split, EqualSplitRequest):
        return _calculate_split(amount_minor=amount_minor, equal_user_ids=split.user_ids,
                                exact_shares=None, percentage_weights=None, share_weights=None)
    if isinstance(split, ExactSplitRequest):
        exact = {item.user_id: item.amount_minor for item in split.shares}
        return _calculate_split(amount_minor=amount_minor, equal_user_ids=None,
                                exact_shares=exact, percentage_weights=None, share_weights=None)
    if isinstance(split, PercentageSplitRequest):
        percentages = {item.user_id: int(item.percentage * 100) for item in split.percentages}
        return _calculate_split(
            amount_minor=amount_minor,
            equal_user_ids=None,
            exact_shares=None,
            percentage_weights=percentages,
            share_weights=None,
        )
    if isinstance(split, SharesSplitRequest):
        shares = {item.user_id: item.shares for item in split.shares}
        return _calculate_split(amount_minor=amount_minor, equal_user_ids=None,
                                exact_shares=None, percentage_weights=None, share_weights=shares)
    raise ExpenseSplitInvalidError

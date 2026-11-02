from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies.auth import CurrentUser
from app.api.routes.expenses import _expense_response
from app.db.session import get_db_session
from app.models.enums import MembershipStatus, TransactionType
from app.models.expense import Expense
from app.models.group import Group, GroupMember
from app.schemas.expenses import ExpenseResponse

router = APIRouter(prefix="/activity", tags=["activity"])


class ActivityItemResponse(BaseModel):
    group_name: str
    expense: ExpenseResponse


class ActivityPageResponse(BaseModel):
    items: list[ActivityItemResponse]
    has_more: bool


@router.get("", response_model=ActivityPageResponse)
def list_activity(
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
    search: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    group_id: Annotated[UUID | None, Query()] = None,
    transaction_type: Annotated[TransactionType | None, Query()] = None,
) -> ActivityPageResponse:
    statement = (
        select(Expense, Group.name)
        .options(selectinload(Expense.splits))
        .join(Group, Group.id == Expense.group_id)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            GroupMember.user_id == current_user.id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    )
    if group_id is not None:
        statement = statement.where(Expense.group_id == group_id)
    if transaction_type is not None:
        statement = statement.where(Expense.transaction_type == transaction_type.value)
    if search and (normalized := search.strip()):
        escaped = normalized.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        statement = statement.where(
            or_(
                Expense.description.ilike(pattern, escape="\\"),
                Expense.category.ilike(pattern, escape="\\"),
            )
        )
    rows = session.execute(
        statement.order_by(
            Expense.expense_date.desc(), Expense.created_at.desc(), Expense.id.desc()
        )
        .limit(limit + 1)
        .offset(offset)
    ).all()
    return ActivityPageResponse(
        items=[
            ActivityItemResponse(group_name=group_name, expense=_expense_response(expense))
            for expense, group_name in rows[:limit]
        ],
        has_more=len(rows) > limit,
    )

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.db.session import get_db_session
from app.schemas.expenses import EXPENSE_CATEGORY_ICONS
from app.schemas.summaries import (
    CategoryTotalResponse,
    CurrentUserSummaryResponse,
    GroupSummaryResponse,
)
from app.services.balances import BalanceAccessRequiredError
from app.services.summaries import get_group_summary

router = APIRouter(prefix="/groups/{group_id}/summary", tags=["group summary"])


@router.get("", response_model=GroupSummaryResponse)
def get_summary(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> GroupSummaryResponse:
    try:
        summary = get_group_summary(
            session,
            group_id=group_id,
            user_id=current_user.id,
        )
    except BalanceAccessRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found.",
        ) from exc

    return GroupSummaryResponse(
        group_id=summary.group.id,
        currency_code=summary.group.currency_code,
        expense_count=summary.expense_count,
        total_expenses_minor=summary.total_expenses_minor,
        income_count=summary.income_count,
        total_income_minor=summary.total_income_minor,
        member_count=summary.member_count,
        current_user=CurrentUserSummaryResponse(
            paid_minor=summary.current_user.paid_minor,
            share_minor=summary.current_user.share_minor,
            received_income_minor=summary.current_user.received_income_minor,
            income_share_minor=summary.current_user.income_share_minor,
            net_balance_minor=summary.current_user.net_balance_minor,
        ),
        category_totals=[
            CategoryTotalResponse(
                category=total.category,
                category_icon_key=EXPENSE_CATEGORY_ICONS[total.category],
                amount_minor=total.amount_minor,
            )
            for total in summary.category_totals
        ],
    )

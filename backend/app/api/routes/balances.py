from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.api.presenters.users import avatar_url_for_user
from app.db.session import get_db_session
from app.schemas.balances import GroupBalancesResponse, MemberBalanceResponse
from app.schemas.users import initials_from_display_name
from app.services.balances import BalanceAccessRequiredError, get_group_balances
from app.storage.avatars import AvatarStorageProtocol, get_avatar_storage

router = APIRouter(prefix="/groups/{group_id}/balances", tags=["balances"])
AvatarStorage = Annotated[AvatarStorageProtocol, Depends(get_avatar_storage)]


@router.get("", response_model=GroupBalancesResponse)
def get_balances(
    group_id: UUID,
    current_user: CurrentUser,
    storage: AvatarStorage,
    session: Annotated[Session, Depends(get_db_session)],
) -> GroupBalancesResponse:
    try:
        result = get_group_balances(
            session,
            group_id=group_id,
            user_id=current_user.id,
        )
    except BalanceAccessRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found.",
        ) from exc

    return GroupBalancesResponse(
        group_id=result.group.id,
        currency_code=result.group.currency_code,
        balances=[
            MemberBalanceResponse(
                user_id=balance.membership.user_id,
                display_name=balance.membership.user.display_name,
                avatar_initials=initials_from_display_name(balance.membership.user.display_name),
                avatar_url=avatar_url_for_user(balance.membership.user, storage),
                membership_status=balance.membership.status,
                total_paid_minor=balance.total_paid_minor,
                total_owed_minor=balance.total_owed_minor,
                total_received_income_minor=balance.total_received_income_minor,
                total_income_share_minor=balance.total_income_share_minor,
                total_settled_out_minor=balance.total_settled_out_minor,
                total_settled_in_minor=balance.total_settled_in_minor,
                net_balance_minor=balance.net_balance_minor,
            )
            for balance in result.balances
        ],
    )

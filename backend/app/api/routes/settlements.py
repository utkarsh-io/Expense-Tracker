from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.db.session import get_db_session
from app.domain.settlements import suggest_settlements
from app.models.attachment import TransactionAttachment
from app.models.group import Group
from app.models.settlement import Settlement
from app.schemas.settlements import (
    SettlementCreateRequest,
    SettlementResponse,
    SettlementSuggestionsResponse,
    SettlementTransferResponse,
)
from app.services.balances import BalanceAccessRequiredError, get_group_balances
from app.services.settlements import (
    SettlementAccessRequiredError,
    SettlementCreationError,
    SettlementForbiddenError,
    SettlementInvalidError,
    create_settlement,
    delete_settlement,
    get_settlement,
    list_settlements,
)
from app.storage.avatars import AvatarStorageError, AvatarStorageProtocol, get_avatar_storage

router = APIRouter(tags=["settlements"])
ObjectStorage = Annotated[AvatarStorageProtocol, Depends(get_avatar_storage)]


@router.get(
    "/groups/{group_id}/settlement-suggestions",
    response_model=SettlementSuggestionsResponse,
)
def get_settlement_suggestions(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> SettlementSuggestionsResponse:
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

    transfers = suggest_settlements(
        {str(balance.membership.user_id): balance.net_balance_minor for balance in result.balances}
    )
    return SettlementSuggestionsResponse(
        group_id=result.group.id,
        currency_code=result.group.currency_code,
        settlements=[
            SettlementTransferResponse(
                from_user_id=UUID(transfer.from_member_id),
                to_user_id=UUID(transfer.to_member_id),
                amount_minor=transfer.amount_minor,
            )
            for transfer in transfers
        ],
    )


@router.post(
    "/groups/{group_id}/settlements",
    response_model=SettlementResponse,
    status_code=status.HTTP_201_CREATED,
)
def create(
    group_id: UUID,
    request: SettlementCreateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> SettlementResponse:
    try:
        group, settlement = create_settlement(
            session,
            group_id=group_id,
            current_user=current_user,
            paid_by_user_id=request.paid_by_user_id,
            received_by_user_id=request.received_by_user_id,
            amount_minor=request.amount_minor,
            settlement_date=request.settlement_date,
            note=request.note,
        )
    except SettlementAccessRequiredError as exc:
        raise _group_not_found() from exc
    except SettlementForbiddenError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the payer or group owner can record this settlement.",
        ) from exc
    except SettlementInvalidError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The settlement does not match the group's outstanding balances.",
        ) from exc
    except SettlementCreationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The settlement could not be recorded.",
        ) from exc
    return _settlement_response(group, settlement)


@router.get(
    "/groups/{group_id}/settlements",
    response_model=list[SettlementResponse],
)
def list_group_settlements(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> list[SettlementResponse]:
    try:
        history = list_settlements(
            session,
            group_id=group_id,
            user_id=current_user.id,
        )
    except SettlementAccessRequiredError as exc:
        raise _group_not_found() from exc
    return [_settlement_response(history.group, settlement) for settlement in history.settlements]


@router.get(
    "/groups/{group_id}/settlements/{settlement_id}",
    response_model=SettlementResponse,
)
def get_one(
    group_id: UUID,
    settlement_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> SettlementResponse:
    try:
        group, settlement = get_settlement(
            session, group_id=group_id, settlement_id=settlement_id, user_id=current_user.id
        )
    except SettlementAccessRequiredError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Settlement not found.") from exc
    return _settlement_response(group, settlement)


@router.delete(
    "/groups/{group_id}/settlements/{settlement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete(
    group_id: UUID,
    settlement_id: UUID,
    current_user: CurrentUser,
    storage: ObjectStorage,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    object_keys = list(
        session.scalars(
            select(TransactionAttachment.object_key).where(
                TransactionAttachment.settlement_id == settlement_id
            )
        )
    )
    try:
        delete_settlement(
            session,
            group_id=group_id,
            settlement_id=settlement_id,
            current_user=current_user,
        )
    except SettlementAccessRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Settlement not found.",
        ) from exc
    except SettlementForbiddenError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the settlement creator or group owner can delete this settlement.",
        ) from exc
    for key in object_keys:
        try:
            storage.delete(key)
        except AvatarStorageError:
            pass
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _settlement_response(group: Group, settlement: Settlement) -> SettlementResponse:
    return SettlementResponse(
        id=settlement.id,
        group_id=settlement.group_id,
        paid_by_user_id=settlement.paid_by_user_id,
        received_by_user_id=settlement.received_by_user_id,
        created_by_user_id=settlement.created_by_user_id,
        amount_minor=settlement.amount_minor,
        currency_code=group.currency_code,
        settlement_date=settlement.settlement_date,
        note=settlement.note,
        created_at=settlement.created_at,
        updated_at=settlement.updated_at,
    )


def _group_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Group not found.",
    )

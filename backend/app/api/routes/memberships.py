from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.db.session import get_db_session
from app.schemas.memberships import MemberRoleUpdateRequest, OwnershipTransferResponse
from app.services.memberships import (
    MembershipAccessRequiredError,
    MembershipConflictError,
    MembershipNotFoundError,
    leave_group,
    remove_group_member,
    transfer_group_ownership,
)

router = APIRouter(prefix="/groups/{group_id}", tags=["group memberships"])


@router.post("/leave", status_code=status.HTTP_204_NO_CONTENT)
def leave(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    try:
        leave_group(session, group_id=group_id, current_user=current_user)
    except MembershipAccessRequiredError as exc:
        raise _group_not_found() from exc
    except MembershipConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    group_id: UUID,
    user_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    try:
        remove_group_member(
            session,
            group_id=group_id,
            target_user_id=user_id,
            current_user=current_user,
        )
    except MembershipAccessRequiredError as exc:
        raise _group_not_found() from exc
    except MembershipNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active group member not found.",
        ) from exc
    except MembershipConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/members/{user_id}/role", response_model=OwnershipTransferResponse)
def update_member_role(
    group_id: UUID,
    user_id: UUID,
    request: MemberRoleUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> OwnershipTransferResponse:
    del request  # The schema currently permits only the owner role.
    try:
        previous_owner_id, new_owner_id = transfer_group_ownership(
            session,
            group_id=group_id,
            target_user_id=user_id,
            current_user=current_user,
        )
    except MembershipAccessRequiredError as exc:
        raise _group_not_found() from exc
    except MembershipNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active group member not found.",
        ) from exc
    except MembershipConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return OwnershipTransferResponse(
        group_id=group_id,
        previous_owner_user_id=previous_owner_id,
        new_owner_user_id=new_owner_id,
    )


def _group_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Group not found.",
    )

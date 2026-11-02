from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.db.session import get_db_session
from app.schemas.invites import (
    InviteCreatedResponse,
    InviteCreateRequest,
    InviteJoinResponse,
    InvitePreviewResponse,
)
from app.services.invites import (
    InviteCreationError,
    InviteUnavailableError,
    OwnerAccessRequiredError,
    create_invite,
    join_group_from_invite,
    preview_invite,
    revoke_invite,
)

router = APIRouter(tags=["group invitations"])


@router.post(
    "/groups/{group_id}/invites",
    response_model=InviteCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
def create(
    group_id: UUID,
    request: InviteCreateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> InviteCreatedResponse:
    try:
        created = create_invite(
            session,
            group_id=group_id,
            current_user=current_user,
            expires_in_days=request.expires_in_days,
        )
    except OwnerAccessRequiredError as exc:
        raise _group_not_found() from exc
    except InviteCreationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="An invitation could not be created.",
        ) from exc

    invite = created.invite
    return InviteCreatedResponse(
        id=invite.id,
        group_id=invite.group_id,
        token=created.raw_token,
        expires_at=invite.expires_at,
        created_at=invite.created_at,
    )


@router.delete(
    "/groups/{group_id}/invites/{invite_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revoke(
    group_id: UUID,
    invite_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    try:
        revoke_invite(
            session,
            group_id=group_id,
            invite_id=invite_id,
            current_user=current_user,
        )
    except OwnerAccessRequiredError as exc:
        raise _group_not_found() from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/invites/{token}", response_model=InvitePreviewResponse)
def preview(
    token: str,
    session: Annotated[Session, Depends(get_db_session)],
) -> InvitePreviewResponse:
    try:
        result = preview_invite(session, raw_token=token)
    except InviteUnavailableError as exc:
        raise _invite_not_found() from exc
    return InvitePreviewResponse(
        group_id=result.group.id,
        group_name=result.group.name,
        currency_code=result.group.currency_code,
        expires_at=result.invite.expires_at,
    )


@router.post("/invites/{token}/join", response_model=InviteJoinResponse)
def join(
    token: str,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> InviteJoinResponse:
    try:
        result = join_group_from_invite(
            session,
            raw_token=token,
            current_user=current_user,
        )
    except InviteUnavailableError as exc:
        raise _invite_not_found() from exc
    return InviteJoinResponse(
        group_id=result.group.id,
        group_name=result.group.name,
        currency_code=result.group.currency_code,
        membership_id=result.membership.id,
        role=result.membership.role,
        status=result.membership.status,
        joined=result.joined,
    )


def _group_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found.")


def _invite_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Invitation is invalid, expired, or revoked.",
    )

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.api.presenters.users import avatar_url_for_user
from app.db.session import get_db_session
from app.models.group import GroupMember
from app.schemas.groups import (
    GroupCreateRequest,
    GroupDetailResponse,
    GroupMemberResponse,
    GroupResponse,
    GroupUpdateRequest,
)
from app.schemas.users import initials_from_display_name
from app.services.groups import (
    GroupAccess,
    GroupCreationError,
    GroupOwnerAccessRequiredError,
    GroupUpdateError,
    create_group,
    get_group_details,
    list_active_groups,
    update_group,
)
from app.storage.avatars import AvatarStorageProtocol, get_avatar_storage

router = APIRouter(prefix="/groups", tags=["groups"])
AvatarStorage = Annotated[AvatarStorageProtocol, Depends(get_avatar_storage)]


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create(
    request: GroupCreateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> GroupResponse:
    try:
        access = create_group(
            session,
            current_user=current_user,
            name=request.name,
            currency_code=request.currency_code,
            description=request.description,
            icon_key=request.icon_key.value,
        )
    except GroupCreationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The group could not be created.",
        ) from exc
    return _group_response(access)


@router.patch("/{group_id}", response_model=GroupResponse)
def update(
    group_id: UUID,
    request: GroupUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> GroupResponse:
    try:
        access = update_group(
            session,
            group_id=group_id,
            current_user=current_user,
            name=request.name,
            description=request.description,
            icon_key=request.icon_key.value if request.icon_key is not None else None,
            description_provided="description" in request.model_fields_set,
        )
    except GroupOwnerAccessRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found.",
        ) from exc
    except GroupUpdateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The group could not be updated.",
        ) from exc
    return _group_response(access)


@router.get("", response_model=list[GroupResponse])
def list_groups(
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> list[GroupResponse]:
    return [
        _group_response(access) for access in list_active_groups(session, user_id=current_user.id)
    ]


@router.get("/{group_id}", response_model=GroupDetailResponse)
def get_group(
    group_id: UUID,
    current_user: CurrentUser,
    storage: AvatarStorage,
    session: Annotated[Session, Depends(get_db_session)],
) -> GroupDetailResponse:
    details = get_group_details(
        session,
        group_id=group_id,
        user_id=current_user.id,
    )
    if details is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found.",
        )

    return GroupDetailResponse(
        **_group_response(details.access).model_dump(),
        members=[_member_response(member, storage) for member in details.members],
    )


def _group_response(access: GroupAccess) -> GroupResponse:
    group = access.group
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        icon_key=group.icon_key,
        currency_code=group.currency_code,
        created_by_user_id=group.created_by_user_id,
        current_user_role=access.membership.role,
        created_at=group.created_at,
        updated_at=group.updated_at,
    )


def _member_response(
    member: GroupMember,
    storage: AvatarStorageProtocol,
) -> GroupMemberResponse:
    return GroupMemberResponse(
        id=member.id,
        user_id=member.user_id,
        display_name=member.user.display_name,
        avatar_initials=initials_from_display_name(member.user.display_name),
        avatar_url=avatar_url_for_user(member.user, storage),
        role=member.role,
        status=member.status,
        joined_at=member.joined_at,
    )

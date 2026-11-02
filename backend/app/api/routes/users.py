from io import BytesIO
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.api.presenters.users import avatar_url_for_user
from app.db.session import get_db_session
from app.schemas.users import UserResponse, UserUpdateRequest
from app.services.users import (
    UserUpdateError,
    remove_avatar,
    replace_avatar,
    update_display_name,
)
from app.storage.avatars import (
    AvatarStorageError,
    AvatarStorageProtocol,
    get_avatar_storage,
)

router = APIRouter(prefix="/users", tags=["users"])
MAX_AVATAR_BYTES = 5 * 1024 * 1024
SUPPORTED_AVATAR_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}

AvatarStorage = Annotated[AvatarStorageProtocol, Depends(get_avatar_storage)]


@router.get("/me", response_model=UserResponse)
def get_me(current_user: CurrentUser, storage: AvatarStorage) -> UserResponse:
    return _user_response(current_user, storage)


@router.patch("/me", response_model=UserResponse)
def update_me(
    request: UserUpdateRequest,
    current_user: CurrentUser,
    storage: AvatarStorage,
    session: Annotated[Session, Depends(get_db_session)],
) -> UserResponse:
    try:
        user = update_display_name(
            session,
            user=current_user,
            display_name=request.display_name,
        )
    except UserUpdateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The user profile could not be updated.",
        ) from exc
    return _user_response(user, storage)


@router.put("/me/avatar", response_model=UserResponse)
async def upload_avatar(
    current_user: CurrentUser,
    storage: AvatarStorage,
    session: Annotated[Session, Depends(get_db_session)],
    avatar: Annotated[UploadFile, File(description="JPEG, PNG, or WebP avatar")],
) -> UserResponse:
    content = await avatar.read(MAX_AVATAR_BYTES + 1)
    await avatar.close()
    if not content:
        raise _invalid_avatar("The avatar file cannot be empty.")
    if len(content) > MAX_AVATAR_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="The avatar file cannot exceed 5 MB.",
        )

    detected_type = _detect_image_type(content)
    if detected_type is None or detected_type != avatar.content_type:
        raise _invalid_avatar("The avatar must be a valid JPEG, PNG, or WebP image.")

    try:
        user = replace_avatar(
            session,
            user=current_user,
            storage=storage,
            content=content,
            content_type=detected_type,
            extension=SUPPORTED_AVATAR_TYPES[detected_type],
        )
    except AvatarStorageError as exc:
        raise _storage_unavailable() from exc
    except UserUpdateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The avatar could not be saved to the user profile.",
        ) from exc
    return _user_response(user, storage)


@router.delete("/me/avatar", status_code=status.HTTP_204_NO_CONTENT)
def delete_avatar(
    current_user: CurrentUser,
    storage: AvatarStorage,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    try:
        remove_avatar(session, user=current_user, storage=storage)
    except UserUpdateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The avatar could not be removed from the user profile.",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _user_response(user: CurrentUser, storage: AvatarStorageProtocol) -> UserResponse:
    avatar_url = avatar_url_for_user(user, storage)
    return UserResponse.model_validate(user).model_copy(update={"avatar_url": avatar_url})


def _detect_image_type(content: bytes) -> str | None:
    format_to_content_type = {
        "JPEG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
    }
    try:
        with Image.open(BytesIO(content)) as image:
            content_type = format_to_content_type.get(image.format or "")
            if content_type is None or image.width > 4096 or image.height > 4096:
                return None
            image.verify()
            return content_type
    except (UnidentifiedImageError, OSError, ValueError):
        return None


def _invalid_avatar(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _storage_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Avatar storage is temporarily unavailable.",
    )

from fastapi import HTTPException, status

from app.models.user import User
from app.storage.avatars import AvatarStorageError, AvatarStorageProtocol


def avatar_url_for_user(user: User, storage: AvatarStorageProtocol) -> str | None:
    if user.avatar_object_key is None:
        return None
    try:
        return storage.signed_url(user.avatar_object_key)
    except AvatarStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Avatar storage is temporarily unavailable.",
        ) from exc

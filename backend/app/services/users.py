import logging
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.storage.avatars import AvatarStorageError, AvatarStorageProtocol

logger = logging.getLogger(__name__)


class UserUpdateError(ValueError):
    pass


def update_display_name(session: Session, *, user: User, display_name: str) -> User:
    user.display_name = " ".join(display_name.split())
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise UserUpdateError from exc
    session.refresh(user)
    return user


def replace_avatar(
    session: Session,
    *,
    user: User,
    storage: AvatarStorageProtocol,
    content: bytes,
    content_type: str,
    extension: str,
) -> User:
    new_key = f"avatars/{user.id}/{uuid4().hex}.{extension}"
    old_key = user.avatar_object_key
    storage.upload(new_key, content, content_type)
    user.avatar_object_key = new_key
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        _delete_best_effort(storage, new_key)
        raise UserUpdateError from exc
    session.refresh(user)
    if old_key is not None:
        _delete_best_effort(storage, old_key)
    return user


def remove_avatar(
    session: Session,
    *,
    user: User,
    storage: AvatarStorageProtocol,
) -> None:
    old_key = user.avatar_object_key
    if old_key is None:
        return
    user.avatar_object_key = None
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise UserUpdateError from exc
    _delete_best_effort(storage, old_key)


def _delete_best_effort(storage: AvatarStorageProtocol, key: str) -> None:
    try:
        storage.delete(key)
    except AvatarStorageError:
        logger.exception("Could not delete obsolete avatar object %s", key)

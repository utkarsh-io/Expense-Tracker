from io import BytesIO
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.db.session import get_db_session
from app.schemas.attachments import AttachmentResponse
from app.services.attachments import (
    AttachmentAccessError,
    AttachmentLimitError,
    AttachmentSaveError,
    add_attachment,
    list_attachments,
    remove_attachment,
)
from app.storage.avatars import AvatarStorageError, AvatarStorageProtocol, get_avatar_storage

router = APIRouter(tags=["transaction attachments"])
Storage = Annotated[AvatarStorageProtocol, Depends(get_avatar_storage)]
MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


@router.get(
    "/groups/{group_id}/{kind}s/{transaction_id}/attachments",
    response_model=list[AttachmentResponse],
)
def list_transaction_attachments(
    group_id: UUID,
    kind: Literal["expense", "settlement"],
    transaction_id: UUID,
    current_user: CurrentUser,
    storage: Storage,
    session: Annotated[Session, Depends(get_db_session)],
) -> list[AttachmentResponse]:
    try:
        attachments = list_attachments(
            session,
            group_id=group_id,
            transaction_kind=kind,
            transaction_id=transaction_id,
            user=current_user,
        )
        return [_response(item, storage) for item in attachments]
    except AttachmentAccessError as exc:
        raise _not_found() from exc
    except AvatarStorageError as exc:
        raise _storage_error() from exc


@router.post(
    "/groups/{group_id}/{kind}s/{transaction_id}/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_transaction_attachment(
    group_id: UUID,
    kind: Literal["expense", "settlement"],
    transaction_id: UUID,
    current_user: CurrentUser,
    storage: Storage,
    session: Annotated[Session, Depends(get_db_session)],
    image: Annotated[UploadFile, File(description="JPEG, PNG, or WebP receipt image")],
) -> AttachmentResponse:
    content = await image.read(MAX_ATTACHMENT_BYTES + 1)
    await image.close()
    if not content or len(content) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            "Image must be between 1 byte and 10 MB.",
        )
    detected = _detect_image(content)
    if detected is None or detected != image.content_type:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Use a valid JPEG, PNG, or WebP image.",
        )
    try:
        attachment = add_attachment(
            session,
            group_id=group_id,
            transaction_kind=kind,
            transaction_id=transaction_id,
            user=current_user,
            storage=storage,
            content=content,
            content_type=detected,
            extension=IMAGE_TYPES[detected],
            original_filename=image.filename or "attachment",
        )
        return _response(attachment, storage)
    except AttachmentLimitError as exc:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "A transaction can have at most 5 images.",
        ) from exc
    except AttachmentAccessError as exc:
        raise _not_found() from exc
    except (AttachmentSaveError, AvatarStorageError) as exc:
        raise _storage_error() from exc


@router.delete(
    "/groups/{group_id}/{kind}s/{transaction_id}/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_transaction_attachment(
    group_id: UUID,
    kind: Literal["expense", "settlement"],
    transaction_id: UUID,
    attachment_id: UUID,
    current_user: CurrentUser,
    storage: Storage,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    try:
        remove_attachment(
            session,
            group_id=group_id,
            transaction_kind=kind,
            transaction_id=transaction_id,
            attachment_id=attachment_id,
            user=current_user,
            storage=storage,
        )
    except AttachmentAccessError as exc:
        raise _not_found() from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _detect_image(content: bytes) -> str | None:
    formats = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
    try:
        with Image.open(BytesIO(content)) as image:
            detected = formats.get(image.format or "")
            if detected is None or image.width > 12000 or image.height > 12000:
                return None
            image.verify()
            return detected
    except (UnidentifiedImageError, OSError, ValueError):
        return None


def _response(item, storage: AvatarStorageProtocol) -> AttachmentResponse:
    return AttachmentResponse(
        id=item.id,
        original_filename=item.original_filename,
        content_type=item.content_type,
        size_bytes=item.size_bytes,
        url=storage.signed_url(item.object_key),
        created_at=item.created_at,
    )


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Transaction or attachment not found.")


def _storage_error() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Attachment storage is unavailable.")

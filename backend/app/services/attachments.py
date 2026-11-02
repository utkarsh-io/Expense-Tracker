import logging
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.attachment import TransactionAttachment
from app.models.enums import GroupRole, MembershipStatus
from app.models.expense import Expense
from app.models.group import GroupMember
from app.models.settlement import Settlement
from app.models.user import User
from app.storage.avatars import AvatarStorageError, AvatarStorageProtocol

logger = logging.getLogger(__name__)


class AttachmentAccessError(ValueError):
    pass


class AttachmentLimitError(ValueError):
    pass


class AttachmentSaveError(ValueError):
    pass


def list_attachments(
    session: Session, *, group_id: UUID, transaction_kind: str, transaction_id: UUID, user: User
) -> list[TransactionAttachment]:
    _get_target(session, group_id, transaction_kind, transaction_id, user.id)
    field = _attachment_field(transaction_kind)
    return list(
        session.scalars(
            select(TransactionAttachment)
            .where(field == transaction_id)
            .order_by(TransactionAttachment.created_at, TransactionAttachment.id)
        )
    )


def add_attachment(
    session: Session,
    *,
    group_id: UUID,
    transaction_kind: str,
    transaction_id: UUID,
    user: User,
    storage: AvatarStorageProtocol,
    content: bytes,
    content_type: str,
    extension: str,
    original_filename: str,
) -> TransactionAttachment:
    target, membership = _get_target(
        session, group_id, transaction_kind, transaction_id, user.id
    )
    if target.created_by_user_id != user.id and membership.role != GroupRole.OWNER:
        raise AttachmentAccessError
    field = _attachment_field(transaction_kind)
    count = session.scalar(
        select(func.count()).select_from(TransactionAttachment).where(field == transaction_id)
    )
    if int(count or 0) >= 5:
        raise AttachmentLimitError

    key = f"transactions/{group_id}/{transaction_kind}/{transaction_id}/{uuid4().hex}.{extension}"
    storage.upload(key, content, content_type)
    attachment = TransactionAttachment(
        expense_id=transaction_id if transaction_kind == "expense" else None,
        settlement_id=transaction_id if transaction_kind == "settlement" else None,
        uploaded_by_user_id=user.id,
        object_key=key,
        original_filename=(original_filename or f"attachment.{extension}")[:255],
        content_type=content_type,
        size_bytes=len(content),
    )
    session.add(attachment)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        _delete_best_effort(storage, key)
        raise AttachmentSaveError from exc
    session.refresh(attachment)
    return attachment


def remove_attachment(
    session: Session,
    *,
    group_id: UUID,
    transaction_kind: str,
    transaction_id: UUID,
    attachment_id: UUID,
    user: User,
    storage: AvatarStorageProtocol,
) -> None:
    target, membership = _get_target(
        session, group_id, transaction_kind, transaction_id, user.id
    )
    field = _attachment_field(transaction_kind)
    attachment = session.scalar(
        select(TransactionAttachment).where(
            TransactionAttachment.id == attachment_id, field == transaction_id
        )
    )
    if attachment is None:
        raise AttachmentAccessError
    if (
        attachment.uploaded_by_user_id != user.id
        and target.created_by_user_id != user.id
        and membership.role != GroupRole.OWNER
    ):
        raise AttachmentAccessError
    key = attachment.object_key
    session.delete(attachment)
    session.commit()
    _delete_best_effort(storage, key)


def _get_target(
    session: Session, group_id: UUID, kind: str, transaction_id: UUID, user_id: UUID
) -> tuple[Expense | Settlement, GroupMember]:
    model = Expense if kind == "expense" else Settlement if kind == "settlement" else None
    if model is None:
        raise AttachmentAccessError
    row = session.execute(
        select(model, GroupMember)
        .join(GroupMember, GroupMember.group_id == model.group_id)
        .where(
            model.id == transaction_id,
            model.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.status == MembershipStatus.ACTIVE,
        )
    ).one_or_none()
    if row is None:
        raise AttachmentAccessError
    return row


def _attachment_field(kind: str):
    if kind == "expense":
        return TransactionAttachment.expense_id
    if kind == "settlement":
        return TransactionAttachment.settlement_id
    raise AttachmentAccessError


def _delete_best_effort(storage: AvatarStorageProtocol, key: str) -> None:
    try:
        storage.delete(key)
    except AvatarStorageError:
        logger.exception("Could not delete transaction attachment %s", key)

from datetime import date
from io import BytesIO
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.core.config import get_settings
from app.db.session import get_db_session
from app.models.attachment import TransactionAttachment
from app.models.enums import ExpenseCategory
from app.models.expense import Expense
from app.schemas.ai_expenses import AIExpenseDraftResponse, AIExpenseParseRequest
from app.schemas.expenses import (
    EXPENSE_CATEGORY_ICONS,
    EqualSplitRequest,
    ExactSplitRequest,
    ExpenseCategoryResponse,
    ExpenseCreateRequest,
    ExpenseResponse,
    ExpenseShareResponse,
    ExpenseUpdateRequest,
    PercentageSplitRequest,
    SharesSplitRequest,
)
from app.services.ai_expenses import (
    ExpenseAIProviderError,
    ExpenseAIUnavailableError,
    ExpenseParserProtocol,
    ExpenseParsingContext,
    ExpenseParsingMember,
    build_expense_draft,
    get_expense_parser,
)
from app.services.expenses import (
    ExpenseAccessRequiredError,
    ExpenseCreationError,
    ExpenseMembersInvalidError,
    ExpenseModificationForbiddenError,
    ExpenseNotFoundError,
    ExpenseSplitInvalidError,
    create_expense,
    delete_expense,
    get_group_expense,
    list_group_expenses,
    update_expense,
)
from app.services.groups import get_group_details
from app.storage.avatars import AvatarStorageError, AvatarStorageProtocol, get_avatar_storage

router = APIRouter(prefix="/groups/{group_id}/expenses", tags=["expenses"])
catalog_router = APIRouter(prefix="/expense-categories", tags=["expense categories"])
ExpenseParser = Annotated[ExpenseParserProtocol, Depends(get_expense_parser)]
ObjectStorage = Annotated[AvatarStorageProtocol, Depends(get_avatar_storage)]

SUPPORTED_AI_AUDIO_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/mp4",
    "audio/mpeg",
    "audio/wav",
    "audio/x-wav",
}


@catalog_router.get("", response_model=list[ExpenseCategoryResponse])
def list_expense_categories() -> list[ExpenseCategoryResponse]:
    return [
        ExpenseCategoryResponse(key=category, icon_key=EXPENSE_CATEGORY_ICONS[category])
        for category in ExpenseCategory
    ]


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create(
    group_id: UUID,
    request: ExpenseCreateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> ExpenseResponse:
    equal_user_ids = None
    exact_shares = None
    percentage_weights = None
    share_weights = None
    if isinstance(request.split, EqualSplitRequest):
        equal_user_ids = request.split.user_ids
    elif isinstance(request.split, ExactSplitRequest):
        exact_shares = {share.user_id: share.amount_minor for share in request.split.shares}
    elif isinstance(request.split, PercentageSplitRequest):
        percentage_weights = {
            item.user_id: int(item.percentage * 100) for item in request.split.percentages
        }
    elif isinstance(request.split, SharesSplitRequest):
        share_weights = {item.user_id: item.shares for item in request.split.shares}

    try:
        expense = create_expense(
            session,
            group_id=group_id,
            current_user=current_user,
            description=request.description,
            transaction_type=request.transaction_type,
            category=request.category,
            amount_minor=request.amount_minor,
            paid_by_user_id=request.paid_by_user_id,
            expense_date=request.expense_date,
            equal_user_ids=equal_user_ids,
            exact_shares=exact_shares,
            percentage_weights=percentage_weights,
            share_weights=share_weights,
        )
    except ExpenseAccessRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found.",
        ) from exc
    except ExpenseMembersInvalidError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The payer and every split participant must be active group members.",
        ) from exc
    except ExpenseSplitInvalidError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The expense split is invalid or does not equal the expense amount.",
        ) from exc
    except ExpenseCreationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The expense could not be created.",
        ) from exc

    return _expense_response(expense)


@router.get("", response_model=list[ExpenseResponse])
def list_expenses(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    search: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    category: Annotated[ExpenseCategory | None, Query()] = None,
) -> list[ExpenseResponse]:
    try:
        expenses = list_group_expenses(
            session,
            group_id=group_id,
            user_id=current_user.id,
            limit=limit,
            offset=offset,
            search=search,
            category=category,
        )
    except ExpenseAccessRequiredError as exc:
        raise _group_not_found() from exc
    return [_expense_response(expense) for expense in expenses]


@router.post("/ai/parse", response_model=AIExpenseDraftResponse)
def parse_expense_text(
    group_id: UUID,
    request: AIExpenseParseRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
    parser: ExpenseParser,
) -> AIExpenseDraftResponse:
    details = get_group_details(session, group_id=group_id, user_id=current_user.id)
    if details is None:
        raise _group_not_found()

    context = ExpenseParsingContext(
        currency_code=details.access.group.currency_code,
        today=date.today(),
        current_user_id=current_user.id,
        intended_transaction_type=request.transaction_type,
        members=[
            ExpenseParsingMember(
                user_id=membership.user_id,
                display_name=membership.user.display_name,
            )
            for membership in details.members
        ],
    )
    try:
        extraction = parser.parse(request.text.strip(), context)
    except ExpenseAIUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ExpenseAIProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    return build_expense_draft(extraction, context)


@router.post("/ai/parse-image", response_model=AIExpenseDraftResponse)
async def parse_expense_image(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
    parser: ExpenseParser,
    image: Annotated[UploadFile, File(description="JPEG, PNG, or WebP transaction image")],
    instruction: Annotated[str, Form(min_length=1, max_length=500)],
    transaction_type: Annotated[str, Form()] = "expense",
) -> AIExpenseDraftResponse:
    if transaction_type not in {"expense", "income", "transfer"}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Invalid transaction type.")
    details = get_group_details(session, group_id=group_id, user_id=current_user.id)
    if details is None:
        raise _group_not_found()
    content = await image.read(10 * 1024 * 1024 + 1)
    await image.close()
    detected = _detect_ai_image(content)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Image cannot exceed 10 MB.")
    if detected is None or detected != image.content_type:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Use a valid JPEG, PNG, or WebP image.",
        )
    context = ExpenseParsingContext(
        currency_code=details.access.group.currency_code,
        today=date.today(),
        current_user_id=current_user.id,
        intended_transaction_type=transaction_type,
        members=[
            ExpenseParsingMember(
                user_id=membership.user_id,
                display_name=membership.user.display_name,
            )
            for membership in details.members
        ],
    )
    try:
        extraction = parser.parse_image(content, detected, instruction.strip(), context)
    except ExpenseAIUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    except ExpenseAIProviderError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    return build_expense_draft(extraction, context)


@router.post("/ai/parse-audio", response_model=AIExpenseDraftResponse)
async def parse_expense_audio(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
    parser: ExpenseParser,
    audio: Annotated[UploadFile, File(description="A short spoken expense description")],
    transaction_type: Annotated[str, Form()] = "expense",
) -> AIExpenseDraftResponse:
    details = get_group_details(session, group_id=group_id, user_id=current_user.id)
    if details is None:
        raise _group_not_found()

    mime_type = (audio.content_type or "").split(";", 1)[0].lower()
    if mime_type not in SUPPORTED_AI_AUDIO_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Use a WebM, OGG, MP4/M4A, MP3, or WAV audio recording.",
        )

    max_bytes = get_settings().ai_audio_max_bytes
    audio_bytes = await audio.read(max_bytes + 1)
    await audio.close()
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The audio recording is empty.",
        )
    if len(audio_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"The audio recording must be {max_bytes // (1024 * 1024)} MB or smaller.",
        )

    if transaction_type not in {"expense", "income"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="transaction_type must be expense or income.",
        )
    context = ExpenseParsingContext(
        currency_code=details.access.group.currency_code,
        today=date.today(),
        current_user_id=current_user.id,
        intended_transaction_type=transaction_type,
        members=[
            ExpenseParsingMember(
                user_id=membership.user_id,
                display_name=membership.user.display_name,
            )
            for membership in details.members
        ],
    )
    try:
        extraction = parser.parse_audio(audio_bytes, mime_type, context)
    except ExpenseAIUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ExpenseAIProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    return build_expense_draft(extraction, context, transcript=extraction.transcript)


@router.get("/{expense_id}", response_model=ExpenseResponse)
def get_expense(
    group_id: UUID,
    expense_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> ExpenseResponse:
    try:
        expense = get_group_expense(
            session,
            group_id=group_id,
            expense_id=expense_id,
            user_id=current_user.id,
        )
    except ExpenseAccessRequiredError as exc:
        raise _group_not_found() from exc
    except ExpenseNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found.",
        ) from exc
    return _expense_response(expense)


@router.patch("/{expense_id}", response_model=ExpenseResponse)
def update(
    group_id: UUID,
    expense_id: UUID,
    request: ExpenseUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> ExpenseResponse:
    equal_user_ids = None
    exact_shares = None
    percentage_weights = None
    share_weights = None
    if isinstance(request.split, EqualSplitRequest):
        equal_user_ids = request.split.user_ids
    elif isinstance(request.split, ExactSplitRequest):
        exact_shares = {share.user_id: share.amount_minor for share in request.split.shares}
    elif isinstance(request.split, PercentageSplitRequest):
        percentage_weights = {
            item.user_id: int(item.percentage * 100) for item in request.split.percentages
        }
    elif isinstance(request.split, SharesSplitRequest):
        share_weights = {item.user_id: item.shares for item in request.split.shares}

    try:
        expense = update_expense(
            session,
            group_id=group_id,
            expense_id=expense_id,
            current_user=current_user,
            description=request.description,
            transaction_type=request.transaction_type,
            category=request.category,
            amount_minor=request.amount_minor,
            paid_by_user_id=request.paid_by_user_id,
            expense_date=request.expense_date,
            equal_user_ids=equal_user_ids,
            exact_shares=exact_shares,
            percentage_weights=percentage_weights,
            share_weights=share_weights,
            split_provided="split" in request.model_fields_set,
        )
    except (ExpenseAccessRequiredError, ExpenseNotFoundError) as exc:
        raise _expense_not_found() from exc
    except ExpenseModificationForbiddenError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the expense creator or group owner can modify this expense.",
        ) from exc
    except ExpenseMembersInvalidError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The payer and every split participant must be active group members.",
        ) from exc
    except ExpenseSplitInvalidError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The expense split is invalid or does not equal the expense amount.",
        ) from exc
    except ExpenseCreationError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The expense could not be updated.",
        ) from exc
    return _expense_response(expense)


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(
    group_id: UUID,
    expense_id: UUID,
    current_user: CurrentUser,
    storage: ObjectStorage,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    object_keys = list(
        session.scalars(
            select(TransactionAttachment.object_key).where(
                TransactionAttachment.expense_id == expense_id
            )
        )
    )
    try:
        delete_expense(
            session,
            group_id=group_id,
            expense_id=expense_id,
            current_user=current_user,
        )
    except (ExpenseAccessRequiredError, ExpenseNotFoundError) as exc:
        raise _expense_not_found() from exc
    except ExpenseModificationForbiddenError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the expense creator or group owner can delete this expense.",
        ) from exc
    for key in object_keys:
        try:
            storage.delete(key)
        except AvatarStorageError:
            pass
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _group_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Group not found.",
    )


def _expense_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Expense not found.",
    )


def _expense_response(expense: Expense) -> ExpenseResponse:
    return ExpenseResponse(
        id=expense.id,
        group_id=expense.group_id,
        description=expense.description,
        category=expense.category,
        category_icon_key=EXPENSE_CATEGORY_ICONS[ExpenseCategory(expense.category)],
        transaction_type=expense.transaction_type,
        amount_minor=expense.amount_minor,
        currency_code=expense.currency_code,
        paid_by_user_id=expense.paid_by_user_id,
        created_by_user_id=expense.created_by_user_id,
        expense_date=expense.expense_date,
        split_type=expense.split_type,
        recurring_rule_id=expense.recurring_rule_id,
        recurrence_date=expense.recurrence_date,
        splits=[
            ExpenseShareResponse(
                user_id=split.user_id,
                amount_minor=split.amount_minor,
                split_value=split.split_value,
            )
            for split in expense.splits
        ],
        created_at=expense.created_at,
        updated_at=expense.updated_at,
    )


def _detect_ai_image(content: bytes) -> str | None:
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

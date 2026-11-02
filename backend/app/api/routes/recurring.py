from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.db.session import get_db_session
from app.models.recurring import RecurringTransaction
from app.schemas.recurring import (
    RecurringProcessResponse,
    RecurringTransactionCreateRequest,
    RecurringTransactionResponse,
    RecurringTransactionStatusRequest,
)
from app.services.expenses import ExpenseMembersInvalidError, ExpenseSplitInvalidError
from app.services.recurring import (
    RecurringAccessRequiredError,
    RecurringCreationError,
    RecurringModificationForbiddenError,
    RecurringNotFoundError,
    archive_recurring_transaction,
    create_recurring_transaction,
    list_recurring_transactions,
    process_due_recurring_transactions,
    set_recurring_status,
)

router = APIRouter(prefix="/groups/{group_id}/recurring-transactions", tags=["recurring"])


@router.post("", response_model=RecurringTransactionResponse, status_code=status.HTTP_201_CREATED)
def create(
    group_id: UUID,
    request: RecurringTransactionCreateRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> RecurringTransactionResponse:
    try:
        rule = create_recurring_transaction(
            session, group_id=group_id, current_user=current_user, request=request
        )
    except RecurringAccessRequiredError as exc:
        raise _not_found() from exc
    except ExpenseMembersInvalidError as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "The payer and every split participant must be active group members.",
        ) from exc
    except ExpenseSplitInvalidError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The split is invalid.") from exc
    except RecurringCreationError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "The schedule could not be created.") from exc
    return _response(rule)


@router.get("", response_model=list[RecurringTransactionResponse])
def list_rules(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> list[RecurringTransactionResponse]:
    try:
        rules = list_recurring_transactions(session, group_id=group_id, user_id=current_user.id)
    except RecurringAccessRequiredError as exc:
        raise _not_found() from exc
    return [_response(rule) for rule in rules]


@router.post("/process-due", response_model=RecurringProcessResponse)
def process_due(
    group_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> RecurringProcessResponse:
    try:
        count = process_due_recurring_transactions(
            session, group_id=group_id, user_id=current_user.id
        )
    except RecurringAccessRequiredError as exc:
        raise _not_found() from exc
    return RecurringProcessResponse(generated_count=count)


@router.patch("/{rule_id}", response_model=RecurringTransactionResponse)
def update_status(
    group_id: UUID,
    rule_id: UUID,
    request: RecurringTransactionStatusRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> RecurringTransactionResponse:
    try:
        rule = set_recurring_status(
            session,
            group_id=group_id,
            rule_id=rule_id,
            current_user=current_user,
            new_status=request.status,
        )
    except RecurringNotFoundError as exc:
        raise _not_found() from exc
    except RecurringModificationForbiddenError as exc:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Only the schedule creator or group owner can change it.",
        ) from exc
    return _response(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive(
    group_id: UUID,
    rule_id: UUID,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> Response:
    try:
        archive_recurring_transaction(
            session, group_id=group_id, rule_id=rule_id, current_user=current_user
        )
    except RecurringNotFoundError as exc:
        raise _not_found() from exc
    except RecurringModificationForbiddenError as exc:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Only the schedule creator or group owner can archive it.",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _response(rule: RecurringTransaction) -> RecurringTransactionResponse:
    return RecurringTransactionResponse(
        id=rule.id,
        group_id=rule.group_id,
        created_by_user_id=rule.created_by_user_id,
        paid_by_user_id=rule.paid_by_user_id,
        transaction_type=rule.transaction_type,
        description=rule.description,
        category=rule.category,
        amount_minor=rule.amount_minor,
        currency_code=rule.currency_code,
        split_type=rule.split_type,
        split=rule.split_config,
        frequency=rule.frequency,
        interval_count=rule.interval_count,
        start_date=rule.start_date,
        next_due_date=rule.next_due_date,
        end_date=rule.end_date,
        last_generated_date=rule.last_generated_date,
        status=rule.status,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Recurring transaction not found.")

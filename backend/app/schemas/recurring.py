from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import (
    ExpenseCategory,
    RecurrenceFrequency,
    RecurringStatus,
    TransactionType,
)
from app.schemas.expenses import ExpenseSplitRequest


class RecurringTransactionCreateRequest(BaseModel):
    transaction_type: TransactionType = TransactionType.EXPENSE
    description: str = Field(min_length=1, max_length=200)
    category: ExpenseCategory = ExpenseCategory.OTHER
    amount_minor: int = Field(gt=0, strict=True)
    paid_by_user_id: UUID
    split: ExpenseSplitRequest
    frequency: RecurrenceFrequency
    interval_count: int = Field(default=1, ge=1, le=365, strict=True)
    start_date: date = Field(default_factory=date.today)
    end_date: date | None = None

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Description cannot be blank.")
        return normalized

    @model_validator(mode="after")
    def validate_dates(self) -> "RecurringTransactionCreateRequest":
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("End date cannot be before the start date.")
        return self


class RecurringTransactionStatusRequest(BaseModel):
    status: RecurringStatus

    @model_validator(mode="after")
    def cannot_archive_with_patch(self) -> "RecurringTransactionStatusRequest":
        if self.status == RecurringStatus.ARCHIVED:
            raise ValueError("Use DELETE to archive a recurring transaction.")
        return self


class RecurringTransactionUpdateRequest(BaseModel):
    description: str = Field(min_length=1, max_length=200)
    category: ExpenseCategory
    amount_minor: int = Field(gt=0, strict=True)
    paid_by_user_id: UUID
    split: ExpenseSplitRequest
    frequency: RecurrenceFrequency
    interval_count: int = Field(ge=1, le=365, strict=True)
    end_date: date | None = None

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Description cannot be blank.")
        return normalized


class RecurringTransactionResponse(BaseModel):
    id: UUID
    group_id: UUID
    created_by_user_id: UUID
    paid_by_user_id: UUID
    transaction_type: TransactionType
    description: str
    category: ExpenseCategory
    amount_minor: int
    currency_code: str
    split_type: str
    split: ExpenseSplitRequest
    preview_splits: list["RecurringShareResponse"]
    frequency: RecurrenceFrequency
    interval_count: int
    start_date: date
    next_due_date: date
    end_date: date | None
    last_generated_date: date | None
    status: RecurringStatus
    created_at: datetime
    updated_at: datetime


class RecurringProcessResponse(BaseModel):
    generated_count: int


class RecurringShareResponse(BaseModel):
    user_id: UUID
    amount_minor: int

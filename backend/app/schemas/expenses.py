from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import ExpenseCategory, TransactionType

EXPENSE_CATEGORY_ICONS: dict[ExpenseCategory, str] = {
    ExpenseCategory.OTHER: "receipt",
    ExpenseCategory.FOOD: "utensils",
    ExpenseCategory.GROCERIES: "shopping-basket",
    ExpenseCategory.TRANSPORT: "car",
    ExpenseCategory.ACCOMMODATION: "hotel",
    ExpenseCategory.ENTERTAINMENT: "clapperboard",
    ExpenseCategory.SHOPPING: "shopping-bag",
    ExpenseCategory.HEALTH: "heart-pulse",
    ExpenseCategory.BILLS: "file-text",
    ExpenseCategory.EDUCATION: "graduation-cap",
    ExpenseCategory.GIFTS: "gift",
    ExpenseCategory.SPORTS: "dumbbell",
    ExpenseCategory.TRAVEL: "plane",
}


class ExpenseCategoryResponse(BaseModel):
    key: ExpenseCategory
    icon_key: str


class EqualSplitRequest(BaseModel):
    type: Literal["equal"]
    user_ids: list[UUID] = Field(min_length=1)

    @field_validator("user_ids")
    @classmethod
    def user_ids_must_be_unique(cls, value: list[UUID]) -> list[UUID]:
        if len(set(value)) != len(value):
            raise ValueError("A user cannot appear more than once in a split.")
        return value


class ExactShareRequest(BaseModel):
    user_id: UUID
    amount_minor: int = Field(ge=0, strict=True)


class ExactSplitRequest(BaseModel):
    type: Literal["exact"]
    shares: list[ExactShareRequest] = Field(min_length=1)

    @model_validator(mode="after")
    def users_must_be_unique(self) -> "ExactSplitRequest":
        user_ids = [share.user_id for share in self.shares]
        if len(set(user_ids)) != len(user_ids):
            raise ValueError("A user cannot appear more than once in a split.")
        return self


class PercentageShareRequest(BaseModel):
    user_id: UUID
    percentage: Decimal = Field(gt=0, le=100, decimal_places=2)


class PercentageSplitRequest(BaseModel):
    type: Literal["percentage"]
    percentages: list[PercentageShareRequest] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_percentages(self) -> "PercentageSplitRequest":
        user_ids = [item.user_id for item in self.percentages]
        if len(set(user_ids)) != len(user_ids):
            raise ValueError("A user cannot appear more than once in a split.")
        if sum(item.percentage for item in self.percentages) != Decimal(100):
            raise ValueError("Percentages must add up to 100.")
        return self


class WeightedShareRequest(BaseModel):
    user_id: UUID
    shares: int = Field(gt=0, strict=True)


class SharesSplitRequest(BaseModel):
    type: Literal["shares"]
    shares: list[WeightedShareRequest] = Field(min_length=1)

    @model_validator(mode="after")
    def users_must_be_unique(self) -> "SharesSplitRequest":
        user_ids = [item.user_id for item in self.shares]
        if len(set(user_ids)) != len(user_ids):
            raise ValueError("A user cannot appear more than once in a split.")
        return self


ExpenseSplitRequest = Annotated[
    EqualSplitRequest | ExactSplitRequest | PercentageSplitRequest | SharesSplitRequest,
    Field(discriminator="type"),
]


class ExpenseCreateRequest(BaseModel):
    transaction_type: TransactionType = TransactionType.EXPENSE
    description: str = Field(min_length=1, max_length=200)
    category: ExpenseCategory = ExpenseCategory.OTHER
    amount_minor: int = Field(gt=0, strict=True)
    paid_by_user_id: UUID
    expense_date: date = Field(default_factory=date.today)
    split: ExpenseSplitRequest

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Description cannot be blank.")
        return normalized


class ExpenseUpdateRequest(BaseModel):
    transaction_type: TransactionType | None = None
    description: str | None = Field(default=None, min_length=1, max_length=200)
    category: ExpenseCategory | None = None
    amount_minor: int | None = Field(default=None, gt=0, strict=True)
    paid_by_user_id: UUID | None = None
    expense_date: date | None = None
    split: ExpenseSplitRequest | None = None

    @model_validator(mode="after")
    def validate_update(self) -> "ExpenseUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        if any(getattr(self, field_name) is None for field_name in self.model_fields_set):
            raise ValueError("Expense fields cannot be null.")
        if "description" in self.model_fields_set:
            assert self.description is not None
            self.description = self.description.strip()
            if not self.description:
                raise ValueError("Description cannot be blank.")
        return self


class ExpenseShareResponse(BaseModel):
    user_id: UUID
    amount_minor: int
    split_value: int


class ExpenseResponse(BaseModel):
    id: UUID
    group_id: UUID
    description: str
    category: ExpenseCategory
    category_icon_key: str
    transaction_type: TransactionType
    amount_minor: int
    currency_code: str
    paid_by_user_id: UUID
    created_by_user_id: UUID
    expense_date: date
    split_type: Literal["equal", "exact", "percentage", "shares"]
    recurring_rule_id: UUID | None = None
    recurrence_date: date | None = None
    splits: list[ExpenseShareResponse]
    created_at: datetime
    updated_at: datetime

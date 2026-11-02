from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import ExpenseCategory
from app.schemas.expenses import ExpenseSplitRequest


class AIExpenseParseRequest(BaseModel):
    text: str = Field(min_length=3, max_length=500)
    transaction_type: Literal["expense", "income", "transfer"] = "expense"


class AIExpenseDraftResponse(BaseModel):
    transaction_type: Literal["expense", "income", "transfer"]
    description: str | None
    category: ExpenseCategory
    amount_minor: int | None
    currency_code: str
    paid_by_user_id: UUID
    received_by_user_id: UUID | None = None
    expense_date: date
    split: ExpenseSplitRequest | None
    missing_fields: list[Literal["description", "amount", "split", "receiver"]]
    assumptions: list[str]
    transcript: str | None = None
    requires_confirmation: Literal[True] = True

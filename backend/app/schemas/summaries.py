from uuid import UUID

from pydantic import BaseModel

from app.models.enums import ExpenseCategory


class CurrentUserSummaryResponse(BaseModel):
    paid_minor: int
    share_minor: int
    received_income_minor: int
    income_share_minor: int
    net_balance_minor: int


class CategoryTotalResponse(BaseModel):
    category: ExpenseCategory
    category_icon_key: str
    amount_minor: int


class GroupSummaryResponse(BaseModel):
    group_id: UUID
    currency_code: str
    expense_count: int
    total_expenses_minor: int
    income_count: int
    total_income_minor: int
    member_count: int
    current_user: CurrentUserSummaryResponse
    category_totals: list[CategoryTotalResponse]

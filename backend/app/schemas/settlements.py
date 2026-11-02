from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class SettlementCreateRequest(BaseModel):
    paid_by_user_id: UUID
    received_by_user_id: UUID
    amount_minor: int = Field(gt=0, strict=True)
    settlement_date: date = Field(default_factory=date.today)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("note")
    @classmethod
    def normalize_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class SettlementResponse(BaseModel):
    id: UUID
    group_id: UUID
    paid_by_user_id: UUID
    received_by_user_id: UUID
    created_by_user_id: UUID
    amount_minor: int
    currency_code: str
    settlement_date: date
    note: str | None
    created_at: datetime
    updated_at: datetime


class SettlementTransferResponse(BaseModel):
    from_user_id: UUID
    to_user_id: UUID
    amount_minor: int


class SettlementSuggestionsResponse(BaseModel):
    group_id: UUID
    currency_code: str
    settlements: list[SettlementTransferResponse]

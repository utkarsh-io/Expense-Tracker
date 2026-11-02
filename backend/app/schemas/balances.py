from uuid import UUID

from pydantic import BaseModel

from app.models.enums import MembershipStatus


class MemberBalanceResponse(BaseModel):
    user_id: UUID
    display_name: str
    avatar_initials: str
    avatar_url: str | None
    membership_status: MembershipStatus
    total_paid_minor: int
    total_owed_minor: int
    total_received_income_minor: int
    total_income_share_minor: int
    total_settled_out_minor: int
    total_settled_in_minor: int
    net_balance_minor: int


class GroupBalancesResponse(BaseModel):
    group_id: UUID
    currency_code: str
    balances: list[MemberBalanceResponse]

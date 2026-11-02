from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import GroupRole, MembershipStatus


class InviteCreateRequest(BaseModel):
    expires_in_days: int = Field(default=7, ge=1, le=30)


class InviteCreatedResponse(BaseModel):
    id: UUID
    group_id: UUID
    token: str
    expires_at: datetime
    created_at: datetime


class InvitePreviewResponse(BaseModel):
    group_id: UUID
    group_name: str
    currency_code: str
    expires_at: datetime


class InviteJoinResponse(BaseModel):
    group_id: UUID
    group_name: str
    currency_code: str
    membership_id: UUID
    role: GroupRole
    status: MembershipStatus
    joined: bool

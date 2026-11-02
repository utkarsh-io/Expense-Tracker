from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class MemberRoleUpdateRequest(BaseModel):
    role: Literal["owner"]


class OwnershipTransferResponse(BaseModel):
    group_id: UUID
    previous_owner_user_id: UUID
    new_owner_user_id: UUID

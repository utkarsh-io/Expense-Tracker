from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import GroupIcon, GroupRole, MembershipStatus


class GroupCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    icon_key: GroupIcon = GroupIcon.DEFAULT
    currency_code: str = Field(min_length=3, max_length=3, pattern=r"^[A-Za-z]{3}$")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Group name cannot be blank.")
        return normalized

    @field_validator("currency_code")
    @classmethod
    def normalize_currency_code(cls, value: str) -> str:
        return value.upper()

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class GroupUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    icon_key: GroupIcon | None = None

    @model_validator(mode="after")
    def validate_update(self) -> "GroupUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        if "name" in self.model_fields_set:
            if self.name is None or not self.name.strip():
                raise ValueError("Group name cannot be blank or null.")
            self.name = self.name.strip()
        if "icon_key" in self.model_fields_set and self.icon_key is None:
            raise ValueError("Group icon cannot be null.")
        if "description" in self.model_fields_set and self.description is not None:
            self.description = self.description.strip() or None
        return self


class GroupResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    icon_key: GroupIcon
    currency_code: str
    created_by_user_id: UUID
    current_user_role: GroupRole
    created_at: datetime
    updated_at: datetime


class GroupMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    display_name: str
    avatar_initials: str
    avatar_url: str | None
    role: GroupRole
    status: MembershipStatus
    joined_at: datetime


class GroupDetailResponse(GroupResponse):
    members: list[GroupMemberResponse]

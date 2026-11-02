from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field, field_validator


def initials_from_display_name(display_name: str) -> str:
    words = display_name.split()
    if not words:
        return "?"
    if len(words) == 1:
        return words[0][0].upper()
    return f"{words[0][0]}{words[-1][0]}".upper()


class UserUpdateRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=100)

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Display name cannot be blank.")
        return normalized


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    display_name: str
    avatar_url: str | None = None
    is_active: bool
    email_verified_at: datetime | None
    created_at: datetime

    @computed_field
    @property
    def avatar_initials(self) -> str:
        return initials_from_display_name(self.display_name)

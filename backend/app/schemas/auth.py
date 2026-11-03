from pydantic import BaseModel, EmailStr, Field, SecretStr

from app.schemas.users import UserResponse


class RegisterRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=100)
    password: SecretStr = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=1, max_length=128)


class GoogleCredentialRequest(BaseModel):
    credential: str = Field(min_length=20, max_length=10000)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse

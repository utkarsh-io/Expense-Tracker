from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    app_name: str = Field(default="expense-tracker-api", validation_alias="APP_NAME")
    environment: str = Field(default="development", validation_alias="APP_ENVIRONMENT")
    database_url: SecretStr | None = Field(default=None, validation_alias="DATABASE_URL")
    database_url_pooled: SecretStr | None = Field(
        default=None,
        validation_alias="DATABASE_URL_POOLED",
    )
    jwt_secret: SecretStr | None = Field(default=None, validation_alias="JWT_SECRET")
    access_token_expire_minutes: int = Field(
        default=15,
        gt=0,
        validation_alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    refresh_token_expire_days: int = Field(
        default=30,
        gt=0,
        validation_alias="REFRESH_TOKEN_EXPIRE_DAYS",
    )
    refresh_cookie_secure: bool = Field(
        default=False,
        validation_alias="REFRESH_COOKIE_SECURE",
    )
    aws_access_key_id: SecretStr | None = Field(
        default=None,
        validation_alias="AWS_ACCESS_KEY_ID",
    )
    aws_secret_access_key: SecretStr | None = Field(
        default=None,
        validation_alias="AWS_SECRET_ACCESS_KEY",
    )
    aws_endpoint_url_s3: str | None = Field(
        default=None,
        validation_alias="AWS_ENDPOINT_URL_S3",
    )
    aws_region: str | None = Field(default=None, validation_alias="AWS_REGION")
    avatar_bucket: str = Field(default="uploads", validation_alias="AVATAR_BUCKET")
    avatar_url_expire_seconds: int = Field(
        default=3600,
        ge=60,
        le=86400,
        validation_alias="AVATAR_URL_EXPIRE_SECONDS",
    )
    cors_allowed_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        validation_alias="CORS_ALLOWED_ORIGINS",
    )
    gemini_api_key: SecretStr | None = Field(default=None, validation_alias="GEMINI_API_KEY")
    google_client_id: str | None = Field(default=None, validation_alias="GOOGLE_CLIENT_ID")
    gemini_model: str = Field(
        default="gemini-3.5-flash-lite",
        validation_alias="GEMINI_MODEL",
    )
    ai_expense_parsing_enabled: bool = Field(
        default=True,
        validation_alias="AI_EXPENSE_PARSING_ENABLED",
    )
    ai_audio_max_bytes: int = Field(
        default=5 * 1024 * 1024,
        ge=1024,
        le=20 * 1024 * 1024,
        validation_alias="AI_AUDIO_MAX_BYTES",
    )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=(PROJECT_DIR / ".env.local", BACKEND_DIR / ".env"),
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

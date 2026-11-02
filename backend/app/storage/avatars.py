from functools import lru_cache
from typing import Protocol

import boto3
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings


class AvatarStorageError(RuntimeError):
    pass


class AvatarStorageConfigurationError(AvatarStorageError):
    pass


class AvatarStorageProtocol(Protocol):
    def upload(self, key: str, content: bytes, content_type: str) -> None: ...

    def delete(self, key: str) -> None: ...

    def signed_url(self, key: str) -> str: ...


class NeonAvatarStorage:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: BaseClient | None = None

    def upload(self, key: str, content: bytes, content_type: str) -> None:
        try:
            self._get_client().put_object(
                Bucket=self.settings.avatar_bucket,
                Key=key,
                Body=content,
                ContentType=content_type,
                CacheControl="private, max-age=3600",
            )
        except (BotoCoreError, ClientError) as exc:
            raise AvatarStorageError("Avatar upload failed.") from exc

    def delete(self, key: str) -> None:
        try:
            self._get_client().delete_object(Bucket=self.settings.avatar_bucket, Key=key)
        except (BotoCoreError, ClientError) as exc:
            raise AvatarStorageError("Avatar deletion failed.") from exc

    def signed_url(self, key: str) -> str:
        try:
            return self._get_client().generate_presigned_url(
                "get_object",
                Params={"Bucket": self.settings.avatar_bucket, "Key": key},
                ExpiresIn=self.settings.avatar_url_expire_seconds,
            )
        except (BotoCoreError, ClientError) as exc:
            raise AvatarStorageError("Avatar URL generation failed.") from exc

    def _get_client(self) -> BaseClient:
        if self._client is not None:
            return self._client
        settings = self.settings
        if (
            settings.aws_access_key_id is None
            or settings.aws_secret_access_key is None
            or settings.aws_endpoint_url_s3 is None
            or settings.aws_region is None
        ):
            raise AvatarStorageConfigurationError(
                "Neon Object Storage credentials are not configured."
            )
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.aws_endpoint_url_s3,
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id.get_secret_value(),
            aws_secret_access_key=settings.aws_secret_access_key.get_secret_value(),
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )
        return self._client


@lru_cache
def get_avatar_storage() -> NeonAvatarStorage:
    return NeonAvatarStorage(get_settings())

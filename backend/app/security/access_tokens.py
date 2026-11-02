from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from jwt import InvalidTokenError

from app.core.config import get_settings
from app.security.exceptions import InvalidAccessTokenError

TOKEN_ISSUER = "expense-tracker-api"
TOKEN_AUDIENCE = "expense-tracker-clients"
TOKEN_ALGORITHM = "HS256"


def create_access_token(
    user_id: UUID,
    *,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    secret = _get_jwt_secret()
    now = datetime.now(UTC)
    expires_at = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))

    return jwt.encode(
        {
            "sub": str(user_id),
            "type": "access",
            "jti": str(uuid4()),
            "iat": now,
            "exp": expires_at,
            "iss": TOKEN_ISSUER,
            "aud": TOKEN_AUDIENCE,
        },
        secret,
        algorithm=TOKEN_ALGORITHM,
    )


def decode_access_token(token: str) -> UUID:
    try:
        payload = jwt.decode(
            token,
            _get_jwt_secret(),
            algorithms=[TOKEN_ALGORITHM],
            issuer=TOKEN_ISSUER,
            audience=TOKEN_AUDIENCE,
            options={
                "require": ["sub", "type", "jti", "iat", "exp", "iss", "aud"],
            },
        )
        if payload["type"] != "access":
            raise InvalidAccessTokenError("Token has the wrong type.")
        return UUID(payload["sub"])
    except (InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise InvalidAccessTokenError("Access token is invalid or expired.") from exc


def _get_jwt_secret() -> str:
    secret = get_settings().jwt_secret
    if secret is None or len(secret.get_secret_value()) < 32:
        raise RuntimeError("JWT_SECRET must contain at least 32 characters.")
    return secret.get_secret_value()

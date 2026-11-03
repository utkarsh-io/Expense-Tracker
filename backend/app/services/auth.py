from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.security.access_tokens import create_access_token
from app.security.passwords import DUMMY_PASSWORD_HASH, hash_password, verify_password
from app.security.refresh_tokens import generate_refresh_token, hash_refresh_token


class EmailAlreadyRegisteredError(ValueError):
    pass


class InvalidCredentialsError(ValueError):
    pass


class InvalidRefreshTokenError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class AuthenticationResult:
    user: User
    access_token: str
    refresh_token: str
    access_token_expires_in: int


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register_user(
    session: Session,
    *,
    email: str,
    display_name: str,
    password: str,
) -> User:
    normalized_email = normalize_email(email)
    existing_user = session.scalar(select(User).where(User.email == normalized_email))
    if existing_user is not None:
        raise EmailAlreadyRegisteredError

    user = User(
        email=normalized_email,
        display_name=display_name.strip(),
        password_hash=hash_password(password),
    )
    session.add(user)

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise EmailAlreadyRegisteredError from exc

    session.refresh(user)
    return user


def authenticate_user(session: Session, *, email: str, password: str) -> AuthenticationResult:
    user = session.scalar(select(User).where(User.email == normalize_email(email)))
    password_hash = (
        user.password_hash if user is not None and user.password_hash else DUMMY_PASSWORD_HASH
    )
    password_matches = verify_password(password, password_hash)

    if user is None or not password_matches or not user.is_active:
        raise InvalidCredentialsError

    return _create_authenticated_session(session, user)


def rotate_refresh_token(session: Session, raw_token: str) -> AuthenticationResult:
    now = datetime.now(UTC)
    stored_token = session.scalar(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash == hash_refresh_token(raw_token),
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .with_for_update()
    )

    if stored_token is None:
        raise InvalidRefreshTokenError

    user = session.get(User, stored_token.user_id)
    if user is None or not user.is_active:
        raise InvalidRefreshTokenError

    stored_token.revoked_at = now
    return _create_authenticated_session(session, user)


def revoke_refresh_token(session: Session, raw_token: str) -> None:
    stored_token = session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(raw_token),
            RefreshToken.revoked_at.is_(None),
        )
    )
    if stored_token is not None:
        stored_token.revoked_at = datetime.now(UTC)
        session.commit()


def get_active_user(session: Session, user_id: UUID) -> User | None:
    user = session.get(User, user_id)
    if user is None or not user.is_active:
        return None
    return user


def _create_authenticated_session(session: Session, user: User) -> AuthenticationResult:
    settings = get_settings()
    raw_refresh_token = generate_refresh_token()
    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh_token),
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
    )
    session.add(refresh_token)
    session.commit()

    return AuthenticationResult(
        user=user,
        access_token=create_access_token(user.id),
        refresh_token=raw_refresh_token,
        access_token_expires_in=settings.access_token_expire_minutes * 60,
    )


def create_authenticated_session(session: Session, user: User) -> AuthenticationResult:
    return _create_authenticated_session(session, user)

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from google.auth.exceptions import GoogleAuthError as GoogleLibraryError
from google.auth.transport import requests
from google.oauth2 import id_token
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import User
from app.models.user_identity import UserIdentity
from app.services.auth import AuthenticationResult, create_authenticated_session, normalize_email


class GoogleAuthError(ValueError):
    pass


class GoogleAccountConflictError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class GoogleIdentity:
    subject: str
    email: str
    name: str


def verify_google_credential(credential: str) -> GoogleIdentity:
    client_id = get_settings().google_client_id
    if not client_id:
        raise GoogleAuthError("Google sign-in is not configured.")
    try:
        claims = id_token.verify_oauth2_token(credential, requests.Request(), client_id)
    except (ValueError, GoogleLibraryError) as exc:
        raise GoogleAuthError("Invalid Google credential.") from exc
    if claims.get("iss") not in ("accounts.google.com", "https://accounts.google.com"):
        raise GoogleAuthError("Invalid Google credential.")
    if claims.get("email_verified") is not True:
        raise GoogleAuthError("Google email is not verified.")
    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject or not isinstance(email, str) or not email:
        raise GoogleAuthError("Invalid Google credential.")
    name = claims.get("name")
    return GoogleIdentity(
        subject,
        normalize_email(email),
        name.strip() if isinstance(name, str) and name.strip() else email.split("@")[0],
    )


def google_sign_in(session: Session, identity: GoogleIdentity) -> AuthenticationResult:
    linked = session.scalar(
        select(UserIdentity).where(
            UserIdentity.provider == "google", UserIdentity.subject == identity.subject
        )
    )
    if linked:
        user = session.get(User, linked.user_id)
        if user is None or not user.is_active:
            raise GoogleAuthError("This account is unavailable.")
        return create_authenticated_session(session, user)

    if session.scalar(select(User.id).where(User.email == identity.email)):
        raise GoogleAccountConflictError(
            "This email already has an account. Sign in with your password, "
            "then connect Google from Profile."
        )

    user = User(
        email=identity.email,
        display_name=identity.name[:100],
        password_hash=None,
        email_verified_at=datetime.now(UTC),
    )
    try:
        session.add(user)
        session.flush()
        session.add(UserIdentity(user_id=user.id, provider="google", subject=identity.subject))
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise GoogleAccountConflictError(
            "This Google account or email is already in use. Please try signing in again."
        ) from exc
    session.refresh(user)
    return create_authenticated_session(session, user)


def google_is_linked(session: Session, user_id: UUID) -> bool:
    return (
        session.scalar(
            select(UserIdentity.id).where(
                UserIdentity.user_id == user_id, UserIdentity.provider == "google"
            )
        )
        is not None
    )


def link_google(session: Session, user: User, identity: GoogleIdentity) -> None:
    if identity.email != user.email:
        raise GoogleAccountConflictError(
            "Use the Google account with the same email as your profile."
        )
    existing = session.scalar(
        select(UserIdentity).where(
            UserIdentity.provider == "google", UserIdentity.subject == identity.subject
        )
    )
    if existing:
        if existing.user_id == user.id:
            return
        raise GoogleAccountConflictError("This Google account is already linked to another user.")
    if google_is_linked(session, user.id):
        raise GoogleAccountConflictError(
            "A different Google account is already linked to your profile."
        )
    session.add(UserIdentity(user_id=user.id, provider="google", subject=identity.subject))
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise GoogleAccountConflictError("This Google account is already linked.") from exc

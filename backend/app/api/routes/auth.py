from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import CurrentUser
from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.auth import GoogleCredentialRequest, LoginRequest, RegisterRequest, TokenResponse
from app.schemas.users import UserResponse
from app.services.auth import (
    AuthenticationResult,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    authenticate_user,
    register_user,
    revoke_refresh_token,
    rotate_refresh_token,
)
from app.services.google_auth import (
    GoogleAccountConflictError,
    GoogleAuthError,
    google_is_linked,
    google_sign_in,
    link_google,
    verify_google_credential,
)

router = APIRouter(prefix="/auth", tags=["authentication"])
REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/auth"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    request: RegisterRequest,
    session: Annotated[Session, Depends(get_db_session)],
) -> UserResponse:
    try:
        user = register_user(
            session,
            email=str(request.email),
            display_name=request.display_name,
            password=request.password.get_secret_value(),
        )
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> TokenResponse:
    try:
        result = authenticate_user(
            session,
            email=str(payload.email),
            password=payload.password.get_secret_value(),
        )
    except InvalidCredentialsError as exc:
        raise _invalid_credentials_response() from exc

    _set_refresh_cookie(response, result.refresh_token, request)
    return _token_response(result)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> TokenResponse:
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw_token is None:
        raise _invalid_refresh_response()

    try:
        result = rotate_refresh_token(session, raw_token)
    except InvalidRefreshTokenError as exc:
        raise _invalid_refresh_response() from exc

    _set_refresh_cookie(response, result.refresh_token, request)
    return _token_response(result)


@router.post("/google", response_model=TokenResponse)
def google_login(
    payload: GoogleCredentialRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> TokenResponse:
    try:
        result = google_sign_in(session, verify_google_credential(payload.credential))
    except GoogleAccountConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    _set_refresh_cookie(response, result.refresh_token, request)
    return _token_response(result)


@router.get("/google/status")
def google_status(
    current_user: CurrentUser, session: Annotated[Session, Depends(get_db_session)]
) -> dict[str, bool]:
    return {"connected": google_is_linked(session, current_user.id)}


@router.post("/google/link", status_code=204)
def connect_google(
    request: GoogleCredentialRequest,
    current_user: CurrentUser,
    session: Annotated[Session, Depends(get_db_session)],
) -> None:
    try:
        link_google(session, current_user, verify_google_credential(request.credential))
    except GoogleAccountConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(get_db_session)],
) -> None:
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw_token is not None:
        revoke_refresh_token(session, raw_token)
    _delete_refresh_cookie(response, request)


def _token_response(result: AuthenticationResult) -> TokenResponse:
    return TokenResponse(
        access_token=result.access_token,
        expires_in=result.access_token_expires_in,
        user=UserResponse.model_validate(result.user),
    )


def _refresh_cookie_path(request: Request) -> str:
    return "/api/auth" if request.url.path.startswith("/api/auth/") else REFRESH_COOKIE_PATH


def _set_refresh_cookie(response: Response, token: str, request: Request) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path=_refresh_cookie_path(request),
        secure=settings.refresh_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _delete_refresh_cookie(response: Response, request: Request) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=_refresh_cookie_path(request),
        secure=settings.refresh_cookie_secure,
        httponly=True,
        samesite="lax",
    )


def _invalid_credentials_response() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Email or password is incorrect.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _invalid_refresh_response() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Refresh token is invalid or expired.",
    )

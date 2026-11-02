import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.auth import REFRESH_COOKIE_NAME
from app.db.engine import get_engine
from app.db.session import get_db_session
from app.main import app
from app.models.refresh_token import RefreshToken
from app.security.refresh_tokens import hash_refresh_token

pytestmark = pytest.mark.integration


def test_complete_authentication_workflow() -> None:
    if os.getenv("RUN_DATABASE_TESTS") != "1":
        pytest.skip("Set RUN_DATABASE_TESTS=1 to run database integration tests.")

    connection = get_engine().connect()
    outer_transaction = connection.begin()
    session = Session(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    def override_session() -> Session:
        return session

    app.dependency_overrides[get_db_session] = override_session

    try:
        with TestClient(app) as client:
            email = f"auth-test-{uuid4().hex}@example.com"
            credentials = {
                "email": email,
                "display_name": "Auth Test User",
                "password": "correct-horse-battery-staple",
            }

            unauthorized_response = client.get("/users/me")
            assert unauthorized_response.status_code == 401

            register_response = client.post("/auth/register", json=credentials)
            assert register_response.status_code == 201
            assert register_response.json()["email"] == email
            assert "password_hash" not in register_response.json()

            duplicate_response = client.post("/auth/register", json=credentials)
            assert duplicate_response.status_code == 409

            failed_login_response = client.post(
                "/auth/login",
                json={"email": email, "password": "wrong-password"},
            )
            assert failed_login_response.status_code == 401

            login_response = client.post(
                "/auth/login",
                json={"email": email.upper(), "password": credentials["password"]},
            )
            assert login_response.status_code == 200
            first_access_token = login_response.json()["access_token"]
            first_refresh_token = client.cookies.get(REFRESH_COOKIE_NAME)
            assert first_refresh_token is not None
            assert "HttpOnly" in login_response.headers["set-cookie"]

            me_response = client.get(
                "/users/me",
                headers={"Authorization": f"Bearer {first_access_token}"},
            )
            assert me_response.status_code == 200
            assert me_response.json()["email"] == email

            refresh_response = client.post("/auth/refresh")
            assert refresh_response.status_code == 200
            second_access_token = refresh_response.json()["access_token"]
            second_refresh_token = client.cookies.get(REFRESH_COOKIE_NAME)
            assert second_access_token != first_access_token
            assert second_refresh_token is not None
            assert second_refresh_token != first_refresh_token

            session.expire_all()
            rotated_token = session.scalar(
                select(RefreshToken).where(
                    RefreshToken.token_hash == hash_refresh_token(first_refresh_token)
                )
            )
            assert rotated_token is not None
            assert rotated_token.revoked_at is not None

            logout_response = client.post("/auth/logout")
            assert logout_response.status_code == 204
            assert REFRESH_COOKIE_NAME not in client.cookies

            session.expire_all()
            logged_out_token = session.scalar(
                select(RefreshToken).where(
                    RefreshToken.token_hash == hash_refresh_token(second_refresh_token)
                )
            )
            assert logged_out_token is not None
            assert logged_out_token.revoked_at is not None

            refresh_after_logout = client.post("/auth/refresh")
            assert refresh_after_logout.status_code == 401
    finally:
        app.dependency_overrides.clear()
        session.close()
        outer_transaction.rollback()
        connection.close()

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.routes import auth as auth_routes
from app.services.google_auth import GoogleIdentity

pytestmark = pytest.mark.integration


def test_google_sign_in_and_explicit_existing_account_link(
    api_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    google_email = f"google-{uuid4().hex}@example.com"
    password_email = f"password-{uuid4().hex}@example.com"
    identities = {
        "google-new-test-credential": GoogleIdentity(
            "google-subject-new", google_email, "Google User"
        ),
        "google-existing-test-credential": GoogleIdentity(
            "google-subject-existing", password_email, "Password User"
        ),
    }
    monkeypatch.setattr(
        auth_routes, "verify_google_credential", lambda credential: identities[credential]
    )

    first = api_client.post("/auth/google", json={"credential": "google-new-test-credential"})
    assert first.status_code == 200
    assert first.json()["user"]["email"] == google_email
    assert first.json()["user"]["email_verified_at"] is not None
    assert (
        api_client.post(
            "/auth/login", json={"email": google_email, "password": "irrelevant"}
        ).status_code
        == 401
    )

    second = api_client.post("/auth/google", json={"credential": "google-new-test-credential"})
    assert second.status_code == 200
    assert second.json()["user"]["id"] == first.json()["user"]["id"]

    password = "correct-horse-battery-staple"
    assert (
        api_client.post(
            "/auth/register",
            json={"email": password_email, "display_name": "Password User", "password": password},
        ).status_code
        == 201
    )
    conflict = api_client.post(
        "/auth/google", json={"credential": "google-existing-test-credential"}
    )
    assert conflict.status_code == 409

    login = api_client.post("/auth/login", json={"email": password_email, "password": password})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert api_client.get("/auth/google/status", headers=headers).json() == {"connected": False}
    assert (
        api_client.post(
            "/auth/google/link",
            json={"credential": "google-existing-test-credential"},
            headers=headers,
        ).status_code
        == 204
    )
    assert api_client.get("/auth/google/status", headers=headers).json() == {"connected": True}

    linked = api_client.post("/auth/google", json={"credential": "google-existing-test-credential"})
    assert linked.status_code == 200
    assert linked.json()["user"]["id"] == login.json()["user"]["id"]

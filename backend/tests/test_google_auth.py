from types import SimpleNamespace

import pytest

from app.services import google_auth


def test_google_credential_uses_configured_audience_and_verified_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, str] = {}

    def fake_verify(credential: str, request: object, audience: str) -> dict[str, object]:
        captured["credential"] = credential
        captured["audience"] = audience
        return {
            "iss": "https://accounts.google.com",
            "sub": "stable-google-subject",
            "email": "Person@Example.com",
            "email_verified": True,
            "name": "Person Example",
        }

    monkeypatch.setattr(
        google_auth, "get_settings", lambda: SimpleNamespace(google_client_id="configured-client")
    )
    monkeypatch.setattr(google_auth.id_token, "verify_oauth2_token", fake_verify)

    identity = google_auth.verify_google_credential("signed-credential")

    assert captured == {"credential": "signed-credential", "audience": "configured-client"}
    assert identity.subject == "stable-google-subject"
    assert identity.email == "person@example.com"
    assert identity.name == "Person Example"


@pytest.mark.parametrize(
    "claims",
    [
        {"iss": "untrusted", "sub": "123", "email": "a@example.com", "email_verified": True},
        {
            "iss": "https://accounts.google.com",
            "sub": "123",
            "email": "a@example.com",
            "email_verified": False,
        },
        {"iss": "https://accounts.google.com", "email": "a@example.com", "email_verified": True},
    ],
)
def test_google_credential_rejects_untrusted_identity(
    monkeypatch: pytest.MonkeyPatch, claims: dict[str, object]
) -> None:
    monkeypatch.setattr(
        google_auth, "get_settings", lambda: SimpleNamespace(google_client_id="configured-client")
    )
    monkeypatch.setattr(google_auth.id_token, "verify_oauth2_token", lambda *args: claims)

    with pytest.raises(google_auth.GoogleAuthError):
        google_auth.verify_google_credential("signed-credential")

from uuid import uuid4

from fastapi.testclient import TestClient


def register_and_login(client: TestClient, label: str) -> tuple[dict[str, object], str]:
    credentials = {
        "email": f"{label}-{uuid4().hex}@example.com",
        "display_name": f"{label.title()} User",
        "password": "correct-horse-battery-staple",
    }
    register_response = client.post("/auth/register", json=credentials)
    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        json={"email": credentials["email"], "password": credentials["password"]},
    )
    assert login_response.status_code == 200
    return register_response.json(), login_response.json()["access_token"]

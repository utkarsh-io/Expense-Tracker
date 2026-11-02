from io import BytesIO
from uuid import UUID

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

from app.main import app
from app.models.user import User
from app.storage.avatars import get_avatar_storage
from tests.integration.helpers import register_and_login


class FakeAvatarStorage:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.deleted_keys: list[str] = []

    def upload(self, key: str, content: bytes, content_type: str) -> None:
        self.objects[key] = (content, content_type)

    def delete(self, key: str) -> None:
        self.deleted_keys.append(key)
        self.objects.pop(key, None)

    def signed_url(self, key: str) -> str:
        return f"https://storage.test/{key}?signed=true"


def image_bytes(image_format: str) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (2, 2), color="blue").save(buffer, format=image_format)
    return buffer.getvalue()


def test_update_profile_and_manage_avatar(
    api_client: TestClient,
    database_session: Session,
) -> None:
    fake_storage = FakeAvatarStorage()
    app.dependency_overrides[get_avatar_storage] = lambda: fake_storage

    user, access_token = register_and_login(api_client, "profile-owner")
    headers = {"Authorization": f"Bearer {access_token}"}

    assert user["avatar_initials"] == "PU"
    assert user["avatar_url"] is None
    assert api_client.patch("/users/me", json={"display_name": "No auth"}).status_code == 401

    invalid_name_response = api_client.patch(
        "/users/me",
        headers=headers,
        json={"display_name": "   "},
    )
    assert invalid_name_response.status_code == 422

    update_response = api_client.patch(
        "/users/me",
        headers=headers,
        json={"display_name": "  Utkarsh   Raj   Kumar  "},
    )
    assert update_response.status_code == 200
    assert update_response.json()["display_name"] == "Utkarsh Raj Kumar"
    assert update_response.json()["avatar_initials"] == "UK"
    assert update_response.json()["avatar_url"] is None

    invalid_image_response = api_client.put(
        "/users/me/avatar",
        headers=headers,
        files={"avatar": ("avatar.png", b"not-an-image", "image/png")},
    )
    assert invalid_image_response.status_code == 422

    oversized_image_response = api_client.put(
        "/users/me/avatar",
        headers=headers,
        files={
            "avatar": (
                "avatar.png",
                b"\x89PNG\r\n\x1a\n" + b"x" * (5 * 1024 * 1024),
                "image/png",
            )
        },
    )
    assert oversized_image_response.status_code == 413

    first_png = image_bytes("PNG")
    upload_response = api_client.put(
        "/users/me/avatar",
        headers=headers,
        files={"avatar": ("avatar.png", first_png, "image/png")},
    )
    assert upload_response.status_code == 200
    first_avatar = upload_response.json()
    assert first_avatar["avatar_initials"] == "UK"
    assert first_avatar["avatar_url"].startswith("https://storage.test/avatars/")

    stored_user = database_session.get(User, UUID(str(user["id"])))
    assert stored_user is not None
    first_key = stored_user.avatar_object_key
    assert first_key is not None
    assert first_key.startswith(f"avatars/{user['id']}/")
    assert first_key.endswith(".png")
    assert fake_storage.objects[first_key] == (first_png, "image/png")

    second_webp = image_bytes("WEBP")
    replacement_response = api_client.put(
        "/users/me/avatar",
        headers=headers,
        files={"avatar": ("avatar.webp", second_webp, "image/webp")},
    )
    assert replacement_response.status_code == 200
    database_session.refresh(stored_user)
    second_key = stored_user.avatar_object_key
    assert second_key is not None
    assert second_key != first_key
    assert second_key.endswith(".webp")
    assert first_key in fake_storage.deleted_keys
    assert first_key not in fake_storage.objects
    assert fake_storage.objects[second_key] == (second_webp, "image/webp")

    me_response = api_client.get("/users/me", headers=headers)
    assert me_response.status_code == 200
    assert second_key in me_response.json()["avatar_url"]

    delete_response = api_client.delete("/users/me/avatar", headers=headers)
    assert delete_response.status_code == 204
    database_session.refresh(stored_user)
    assert stored_user.avatar_object_key is None
    assert second_key in fake_storage.deleted_keys
    assert api_client.get("/users/me", headers=headers).json()["avatar_url"] is None

    assert api_client.delete("/users/me/avatar", headers=headers).status_code == 204

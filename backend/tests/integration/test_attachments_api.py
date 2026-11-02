from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.storage.avatars import get_avatar_storage
from tests.integration.helpers import register_and_login


class FakeStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def upload(self, key: str, content: bytes, content_type: str) -> None:
        del content_type
        self.objects[key] = content

    def delete(self, key: str) -> None:
        self.objects.pop(key, None)

    def signed_url(self, key: str) -> str:
        return f"https://storage.test/{key}"


def test_upload_list_and_delete_expense_attachment(api_client: TestClient) -> None:
    user, token = register_and_login(api_client, "attachment-owner")
    headers = {"Authorization": f"Bearer {token}"}
    group_id = api_client.post(
        "/groups",
        headers=headers,
        json={"name": "Receipts", "currency_code": "INR"},
    ).json()["id"]
    expense_id = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=headers,
        json={
            "description": "Dinner",
            "amount_minor": 50000,
            "paid_by_user_id": user["id"],
            "split": {"type": "equal", "user_ids": [user["id"]]},
        },
    ).json()["id"]
    image = BytesIO()
    Image.new("RGB", (24, 24), "white").save(image, "PNG")
    storage = FakeStorage()
    app.dependency_overrides[get_avatar_storage] = lambda: storage

    upload = api_client.post(
        f"/groups/{group_id}/expenses/{expense_id}/attachments",
        headers=headers,
        files={"image": ("bill.png", image.getvalue(), "image/png")},
    )
    assert upload.status_code == 201
    attachment = upload.json()
    assert attachment["original_filename"] == "bill.png"
    assert attachment["url"].startswith("https://storage.test/transactions/")
    assert len(storage.objects) == 1

    listed = api_client.get(
        f"/groups/{group_id}/expenses/{expense_id}/attachments", headers=headers
    )
    assert listed.status_code == 200
    assert listed.json() == [attachment]

    deleted = api_client.delete(
        f"/groups/{group_id}/expenses/{expense_id}/attachments/{attachment['id']}",
        headers=headers,
    )
    assert deleted.status_code == 204
    assert storage.objects == {}

from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import app
from app.models.enums import GroupRole, MembershipStatus
from app.models.group import Group, GroupMember
from app.models.user import User
from app.storage.avatars import get_avatar_storage
from tests.integration.helpers import register_and_login


class SignedAvatarStorage:
    def upload(self, key: str, content: bytes, content_type: str) -> None:
        raise NotImplementedError

    def delete(self, key: str) -> None:
        raise NotImplementedError

    def signed_url(self, key: str) -> str:
        return f"https://storage.test/{key}?signed=true"


def test_create_list_and_get_group(
    api_client: TestClient,
    database_session: Session,
) -> None:
    owner, owner_access_token = register_and_login(api_client, "group-owner")
    owner_headers = {"Authorization": f"Bearer {owner_access_token}"}

    unauthenticated_response = api_client.get("/groups")
    assert unauthenticated_response.status_code == 401

    invalid_response = api_client.post(
        "/groups",
        headers=owner_headers,
        json={"name": "Trip", "currency_code": "rupees"},
    )
    assert invalid_response.status_code == 422

    create_response = api_client.post(
        "/groups",
        headers=owner_headers,
        json={
            "name": "  Goa Trip  ",
            "description": "  Shared holiday expenses  ",
            "icon_key": "beach",
            "currency_code": "inr",
        },
    )
    assert create_response.status_code == 201
    created_group = create_response.json()
    assert created_group["name"] == "Goa Trip"
    assert created_group["description"] == "Shared holiday expenses"
    assert created_group["icon_key"] == "beach"
    assert created_group["currency_code"] == "INR"
    assert created_group["current_user_role"] == "owner"
    assert created_group["created_by_user_id"] == owner["id"]

    group_id = UUID(created_group["id"])
    stored_group = database_session.get(Group, group_id)
    assert stored_group is not None
    assert stored_group.description == "Shared holiday expenses"
    assert stored_group.icon_key == "beach"
    owner_membership = database_session.scalar(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == UUID(owner["id"]),
        )
    )
    assert owner_membership is not None
    assert owner_membership.role == GroupRole.OWNER
    assert owner_membership.status == MembershipStatus.ACTIVE

    list_response = api_client.get("/groups", headers=owner_headers)
    assert list_response.status_code == 200
    assert [group["id"] for group in list_response.json()] == [created_group["id"]]

    owner_user = database_session.get(User, UUID(owner["id"]))
    assert owner_user is not None
    owner_user.avatar_object_key = f"avatars/{owner['id']}/profile.png"
    database_session.commit()
    app.dependency_overrides[get_avatar_storage] = SignedAvatarStorage

    details_response = api_client.get(f"/groups/{group_id}", headers=owner_headers)
    assert details_response.status_code == 200
    details = details_response.json()
    assert details["id"] == created_group["id"]
    assert details["members"] == [
        {
            "id": str(owner_membership.id),
            "user_id": owner["id"],
            "display_name": owner["display_name"],
            "avatar_initials": "GU",
            "avatar_url": (f"https://storage.test/avatars/{owner['id']}/profile.png?signed=true"),
            "role": "owner",
            "status": "active",
            "joined_at": owner_membership.joined_at.isoformat().replace("+00:00", "Z"),
        }
    ]

    assert (
        api_client.patch(
            f"/groups/{group_id}",
            headers=owner_headers,
            json={},
        ).status_code
        == 422
    )
    assert (
        api_client.patch(
            f"/groups/{group_id}",
            headers=owner_headers,
            json={"icon_key": "spaceship"},
        ).status_code
        == 422
    )
    update_response = api_client.patch(
        f"/groups/{group_id}",
        headers=owner_headers,
        json={
            "name": "Goa Weekend",
            "description": "Food and travel costs",
            "icon_key": "city",
        },
    )
    assert update_response.status_code == 200
    updated_group = update_response.json()
    assert updated_group["name"] == "Goa Weekend"
    assert updated_group["description"] == "Food and travel costs"
    assert updated_group["icon_key"] == "city"

    clear_description_response = api_client.patch(
        f"/groups/{group_id}",
        headers=owner_headers,
        json={"description": None},
    )
    assert clear_description_response.status_code == 200
    assert clear_description_response.json()["description"] is None

    _, outsider_access_token = register_and_login(api_client, "group-outsider")
    outsider_response = api_client.get(
        f"/groups/{group_id}",
        headers={"Authorization": f"Bearer {outsider_access_token}"},
    )
    assert outsider_response.status_code == 404
    outsider_update_response = api_client.patch(
        f"/groups/{group_id}",
        headers={"Authorization": f"Bearer {outsider_access_token}"},
        json={"icon_key": "party"},
    )
    assert outsider_update_response.status_code == 404

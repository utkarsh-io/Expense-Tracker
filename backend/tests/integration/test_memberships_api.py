from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import GroupRole, MembershipStatus
from app.models.group import GroupMember
from tests.integration.helpers import register_and_login


def test_leave_remove_rejoin_and_transfer_ownership(
    api_client: TestClient,
    database_session: Session,
) -> None:
    owner, owner_token = register_and_login(api_client, "membership-owner")
    member, member_token = register_and_login(api_client, "membership-member")
    outsider, outsider_token = register_and_login(api_client, "membership-outsider")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    member_headers = {"Authorization": f"Bearer {member_token}"}
    outsider_headers = {"Authorization": f"Bearer {outsider_token}"}

    group_response = api_client.post(
        "/groups",
        headers=owner_headers,
        json={"name": "Membership Test Group", "currency_code": "INR"},
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    invite_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=owner_headers,
        json={"expires_in_days": 1},
    )
    assert invite_response.status_code == 201
    invite_token = invite_response.json()["token"]
    assert (
        api_client.post(
            f"/invites/{invite_token}/join",
            headers=member_headers,
        ).status_code
        == 200
    )

    assert (
        api_client.post(
            f"/groups/{group_id}/leave",
            headers=owner_headers,
        ).status_code
        == 409
    )
    assert (
        api_client.delete(
            f"/groups/{group_id}/members/{owner['id']}",
            headers=owner_headers,
        ).status_code
        == 409
    )
    assert (
        api_client.delete(
            f"/groups/{group_id}/members/{member['id']}",
            headers=outsider_headers,
        ).status_code
        == 404
    )
    assert (
        api_client.delete(
            f"/groups/{group_id}/members/{owner['id']}",
            headers=member_headers,
        ).status_code
        == 404
    )
    assert (
        api_client.patch(
            f"/groups/{group_id}/members/{outsider['id']}/role",
            headers=owner_headers,
            json={"role": "owner"},
        ).status_code
        == 404
    )
    assert (
        api_client.patch(
            f"/groups/{group_id}/members/{member['id']}/role",
            headers=owner_headers,
            json={"role": "member"},
        ).status_code
        == 422
    )

    transfer_response = api_client.patch(
        f"/groups/{group_id}/members/{member['id']}/role",
        headers=owner_headers,
        json={"role": "owner"},
    )
    assert transfer_response.status_code == 200
    assert transfer_response.json() == {
        "group_id": group_id,
        "previous_owner_user_id": owner["id"],
        "new_owner_user_id": member["id"],
    }

    memberships = {
        membership.user_id: membership
        for membership in database_session.scalars(
            select(GroupMember).where(GroupMember.group_id == UUID(group_id))
        )
    }
    assert memberships[UUID(owner["id"])].role == GroupRole.MEMBER
    assert memberships[UUID(member["id"])].role == GroupRole.OWNER

    assert (
        api_client.post(
            f"/groups/{group_id}/leave",
            headers=owner_headers,
        ).status_code
        == 204
    )
    assert api_client.get(f"/groups/{group_id}", headers=owner_headers).status_code == 404

    rejoin_invite_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=member_headers,
        json={"expires_in_days": 1},
    )
    assert rejoin_invite_response.status_code == 201
    rejoin_token = rejoin_invite_response.json()["token"]
    rejoin_response = api_client.post(
        f"/invites/{rejoin_token}/join",
        headers=owner_headers,
    )
    assert rejoin_response.status_code == 200
    assert rejoin_response.json()["joined"] is True
    assert rejoin_response.json()["role"] == "member"

    assert (
        api_client.delete(
            f"/groups/{group_id}/members/{member['id']}",
            headers=member_headers,
        ).status_code
        == 409
    )
    assert (
        api_client.delete(
            f"/groups/{group_id}/members/{member['id']}",
            headers=owner_headers,
        ).status_code
        == 404
    )

    remove_response = api_client.delete(
        f"/groups/{group_id}/members/{owner['id']}",
        headers=member_headers,
    )
    assert remove_response.status_code == 204
    database_session.refresh(memberships[UUID(owner["id"])])
    assert memberships[UUID(owner["id"])].status == MembershipStatus.REMOVED
    assert memberships[UUID(owner["id"])].left_at is not None
    assert api_client.get(f"/groups/{group_id}", headers=owner_headers).status_code == 404

    removed_rejoin_response = api_client.post(
        f"/invites/{rejoin_token}/join",
        headers=owner_headers,
    )
    assert removed_rejoin_response.status_code == 200
    assert removed_rejoin_response.json()["joined"] is True
    database_session.refresh(memberships[UUID(owner["id"])])
    assert memberships[UUID(owner["id"])].role == GroupRole.MEMBER
    assert memberships[UUID(owner["id"])].status == MembershipStatus.ACTIVE
    assert memberships[UUID(owner["id"])].left_at is None

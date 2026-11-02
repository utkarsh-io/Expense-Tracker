from datetime import UTC, datetime
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import GroupRole, MembershipStatus
from app.models.group import GroupMember
from app.models.group_invite import GroupInvite
from app.security.invite_tokens import hash_invite_token
from tests.integration.helpers import register_and_login


def test_create_preview_join_reactivate_and_revoke_invite(
    api_client: TestClient,
    database_session: Session,
) -> None:
    owner, owner_token = register_and_login(api_client, "invite-owner")
    joiner, joiner_token = register_and_login(api_client, "invite-joiner")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    joiner_headers = {"Authorization": f"Bearer {joiner_token}"}

    group_response = api_client.post(
        "/groups",
        headers=owner_headers,
        json={"name": "Invite Test Trip", "currency_code": "INR"},
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    non_owner_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=joiner_headers,
        json={"expires_in_days": 7},
    )
    assert non_owner_response.status_code == 404

    create_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=owner_headers,
        json={"expires_in_days": 7},
    )
    assert create_response.status_code == 201
    created_invite = create_response.json()
    raw_token = created_invite["token"]

    stored_invite = database_session.get(GroupInvite, UUID(created_invite["id"]))
    assert stored_invite is not None
    assert stored_invite.token_hash == hash_invite_token(raw_token)
    assert stored_invite.token_hash != raw_token

    preview_response = api_client.get(f"/invites/{raw_token}")
    assert preview_response.status_code == 200
    assert preview_response.json()["group_name"] == "Invite Test Trip"
    assert "members" not in preview_response.json()

    unauthenticated_join = api_client.post(f"/invites/{raw_token}/join")
    assert unauthenticated_join.status_code == 401

    join_response = api_client.post(
        f"/invites/{raw_token}/join",
        headers=joiner_headers,
    )
    assert join_response.status_code == 200
    assert join_response.json()["joined"] is True
    assert join_response.json()["role"] == "member"
    assert join_response.json()["status"] == "active"

    repeat_join_response = api_client.post(
        f"/invites/{raw_token}/join",
        headers=joiner_headers,
    )
    assert repeat_join_response.status_code == 200
    assert repeat_join_response.json()["joined"] is False

    owner_details = api_client.get(f"/groups/{group_id}", headers=owner_headers)
    assert owner_details.status_code == 200
    assert {member["user_id"] for member in owner_details.json()["members"]} == {
        owner["id"],
        joiner["id"],
    }

    membership = database_session.scalar(
        select(GroupMember).where(
            GroupMember.group_id == UUID(group_id),
            GroupMember.user_id == UUID(joiner["id"]),
        )
    )
    assert membership is not None
    membership.status = MembershipStatus.LEFT
    membership.left_at = datetime.now(UTC)
    database_session.commit()

    second_invite_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=owner_headers,
        json={"expires_in_days": 1},
    )
    second_token = second_invite_response.json()["token"]
    rejoin_response = api_client.post(
        f"/invites/{second_token}/join",
        headers=joiner_headers,
    )
    assert rejoin_response.status_code == 200
    assert rejoin_response.json()["joined"] is True

    database_session.refresh(membership)
    assert membership.role == GroupRole.MEMBER
    assert membership.status == MembershipStatus.ACTIVE
    assert membership.left_at is None

    revoke_response = api_client.delete(
        f"/groups/{group_id}/invites/{created_invite['id']}",
        headers=owner_headers,
    )
    assert revoke_response.status_code == 204

    revoked_preview = api_client.get(f"/invites/{raw_token}")
    assert revoked_preview.status_code == 404
    revoked_join = api_client.post(
        f"/invites/{raw_token}/join",
        headers=joiner_headers,
    )
    assert revoked_join.status_code == 404

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.integration.helpers import register_and_login


def test_create_and_update_percentage_and_share_splits(
    api_client: TestClient,
    database_session: Session,
) -> None:
    del database_session  # The API assertions cover persisted responses in this workflow.
    owner, owner_token = register_and_login(api_client, "proportional-owner")
    member, member_token = register_and_login(api_client, "proportional-member")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    member_headers = {"Authorization": f"Bearer {member_token}"}

    group_response = api_client.post(
        "/groups",
        headers=owner_headers,
        json={"name": "Proportional Split Group", "currency_code": "INR"},
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    invite_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=owner_headers,
        json={"expires_in_days": 1},
    )
    assert invite_response.status_code == 201
    assert (
        api_client.post(
            f"/invites/{invite_response.json()['token']}/join",
            headers=member_headers,
        ).status_code
        == 200
    )

    percentage_request = {
        "description": "Percentage split",
        "amount_minor": 101,
        "paid_by_user_id": owner["id"],
        "expense_date": "2026-11-01",
        "split": {
            "type": "percentage",
            "percentages": [
                {"user_id": owner["id"], "percentage": "33.33"},
                {"user_id": member["id"], "percentage": "66.67"},
            ],
        },
    }
    percentage_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=owner_headers,
        json=percentage_request,
    )
    assert percentage_response.status_code == 201
    percentage_expense = percentage_response.json()
    assert percentage_expense["split_type"] == "percentage"
    assert {split["user_id"]: split["amount_minor"] for split in percentage_expense["splits"]} == {
        owner["id"]: 34,
        member["id"]: 67,
    }
    assert {split["user_id"]: split["split_value"] for split in percentage_expense["splits"]} == {
        owner["id"]: 3333,
        member["id"]: 6667,
    }

    invalid_percentage_request = percentage_request | {
        "split": {
            "type": "percentage",
            "percentages": [
                {"user_id": owner["id"], "percentage": "60"},
                {"user_id": member["id"], "percentage": "39.99"},
            ],
        }
    }
    assert (
        api_client.post(
            f"/groups/{group_id}/expenses",
            headers=owner_headers,
            json=invalid_percentage_request,
        ).status_code
        == 422
    )

    shares_request = {
        "description": "Weighted split",
        "amount_minor": 100,
        "paid_by_user_id": member["id"],
        "expense_date": "2026-11-02",
        "split": {
            "type": "shares",
            "shares": [
                {"user_id": owner["id"], "shares": 1},
                {"user_id": member["id"], "shares": 2},
            ],
        },
    }
    shares_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=member_headers,
        json=shares_request,
    )
    assert shares_response.status_code == 201
    assert shares_response.json()["split_type"] == "shares"
    assert {
        split["user_id"]: split["amount_minor"] for split in shares_response.json()["splits"]
    } == {
        owner["id"]: 33,
        member["id"]: 67,
    }
    assert {
        split["user_id"]: split["split_value"] for split in shares_response.json()["splits"]
    } == {
        owner["id"]: 1,
        member["id"]: 2,
    }

    update_response = api_client.patch(
        f"/groups/{group_id}/expenses/{percentage_expense['id']}",
        headers=owner_headers,
        json={
            "amount_minor": 103,
            "split": {
                "type": "shares",
                "shares": [
                    {"user_id": owner["id"], "shares": 1},
                    {"user_id": member["id"], "shares": 2},
                ],
            },
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["split_type"] == "shares"
    assert {
        split["user_id"]: split["amount_minor"] for split in update_response.json()["splits"]
    } == {
        owner["id"]: 34,
        member["id"]: 69,
    }

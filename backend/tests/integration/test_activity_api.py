from fastapi.testclient import TestClient

from tests.integration.helpers import register_and_login


def test_activity_search_filters_to_accessible_groups(api_client: TestClient) -> None:
    owner, token = register_and_login(api_client, "activity-owner")
    _, other_token = register_and_login(api_client, "activity-other")
    headers = {"Authorization": f"Bearer {token}"}
    group = api_client.post(
        "/groups", headers=headers, json={"name": "Trip", "currency_code": "INR"}
    ).json()
    created = api_client.post(
        f"/groups/{group['id']}/expenses",
        headers=headers,
        json={
            "transaction_type": "expense",
            "description": "Dinner",
            "category": "food",
            "amount_minor": 50000,
            "paid_by_user_id": owner["id"],
            "expense_date": "2026-01-01",
            "split": {"type": "equal", "user_ids": [owner["id"]]},
        },
    )
    assert created.status_code == 201

    result = api_client.get("/activity?search=dinner&transaction_type=expense", headers=headers)
    assert result.status_code == 200
    assert result.json()["items"][0]["expense"]["id"] == created.json()["id"]
    assert result.json()["items"][0]["group_name"] == "Trip"

    hidden = api_client.get(
        "/activity", headers={"Authorization": f"Bearer {other_token}"}
    )
    assert hidden.status_code == 200
    assert hidden.json()["items"] == []

from datetime import date

from fastapi.testclient import TestClient

from tests.integration.helpers import register_and_login


def test_recurring_expense_is_generated_once_and_can_be_paused(
    api_client: TestClient,
) -> None:
    owner, token = register_and_login(api_client, "recurring-owner")
    headers = {"Authorization": f"Bearer {token}"}
    group = api_client.post(
        "/groups",
        headers=headers,
        json={"name": "Recurring home", "currency_code": "INR"},
    ).json()

    response = api_client.post(
        f"/groups/{group['id']}/recurring-transactions",
        headers=headers,
        json={
            "transaction_type": "expense",
            "description": "Monthly rent",
            "category": "accommodation",
            "amount_minor": 250000,
            "paid_by_user_id": owner["id"],
            "split": {"type": "equal", "user_ids": [owner["id"]]},
            "frequency": "monthly",
            "interval_count": 1,
            "start_date": date.today().isoformat(),
            "end_date": None,
        },
    )

    assert response.status_code == 201
    rule = response.json()
    assert rule["status"] == "active"
    assert rule["last_generated_date"] == date.today().isoformat()

    first_process = api_client.post(
        f"/groups/{group['id']}/recurring-transactions/process-due", headers=headers
    )
    second_process = api_client.post(
        f"/groups/{group['id']}/recurring-transactions/process-due", headers=headers
    )
    assert first_process.json()["generated_count"] == 0
    assert second_process.json()["generated_count"] == 0

    expenses = api_client.get(f"/groups/{group['id']}/expenses", headers=headers).json()
    assert len(expenses) == 1
    assert expenses[0]["recurring_rule_id"] == rule["id"]
    assert expenses[0]["recurrence_date"] == date.today().isoformat()

    paused = api_client.patch(
        f"/groups/{group['id']}/recurring-transactions/{rule['id']}",
        headers=headers,
        json={"status": "paused"},
    )
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    detail = api_client.get(
        f"/groups/{group['id']}/recurring-transactions/{rule['id']}", headers=headers
    )
    assert detail.status_code == 200
    assert detail.json()["preview_splits"] == [
        {"user_id": owner["id"], "amount_minor": 250000}
    ]

    occurrences = api_client.get(
        f"/groups/{group['id']}/recurring-transactions/{rule['id']}/occurrences",
        headers=headers,
    )
    assert occurrences.status_code == 200
    assert len(occurrences.json()) == 1

    edited = api_client.put(
        f"/groups/{group['id']}/recurring-transactions/{rule['id']}",
        headers=headers,
        json={
            "description": "Weekly rent",
            "category": "accommodation",
            "amount_minor": 200000,
            "paid_by_user_id": owner["id"],
            "split": {"type": "equal", "user_ids": [owner["id"]]},
            "frequency": "weekly",
            "interval_count": 1,
            "end_date": None,
        },
    )
    assert edited.status_code == 200
    assert edited.json()["next_due_date"] != rule["next_due_date"]
    assert edited.json()["preview_splits"][0]["amount_minor"] == 200000
    assert occurrences.json()[0]["amount_minor"] == 250000

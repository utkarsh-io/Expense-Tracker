from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import MembershipStatus
from app.models.expense import Expense, ExpenseSplit
from app.models.group import GroupMember
from app.models.settlement import Settlement
from tests.integration.helpers import register_and_login


def test_create_income_and_reverse_its_balance_effect(api_client: TestClient) -> None:
    owner, owner_token = register_and_login(api_client, "income-owner")
    member, member_token = register_and_login(api_client, "income-member")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    member_headers = {"Authorization": f"Bearer {member_token}"}
    group_id = api_client.post(
        "/groups",
        headers=owner_headers,
        json={"name": "Income Test", "currency_code": "INR"},
    ).json()["id"]
    invite = api_client.post(
        f"/groups/{group_id}/invites",
        headers=owner_headers,
        json={"expires_in_days": 1},
    ).json()
    api_client.post(f"/invites/{invite['token']}/join", headers=member_headers)

    response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=owner_headers,
        json={
            "transaction_type": "income",
            "description": "Hotel refund",
            "category": "accommodation",
            "amount_minor": 300,
            "paid_by_user_id": owner["id"],
            "expense_date": "2026-11-02",
            "split": {"type": "equal", "user_ids": [owner["id"], member["id"]]},
        },
    )

    assert response.status_code == 201
    assert response.json()["transaction_type"] == "income"
    balances = api_client.get(
        f"/groups/{group_id}/balances",
        headers=owner_headers,
    ).json()["balances"]
    by_user = {item["user_id"]: item for item in balances}
    assert by_user[owner["id"]]["net_balance_minor"] == -150
    assert by_user[owner["id"]]["total_received_income_minor"] == 300
    assert by_user[owner["id"]]["total_income_share_minor"] == 150
    assert by_user[member["id"]]["net_balance_minor"] == 150

    summary = api_client.get(
        f"/groups/{group_id}/summary",
        headers=owner_headers,
    ).json()
    assert summary["expense_count"] == 0
    assert summary["total_expenses_minor"] == 0
    assert summary["income_count"] == 1
    assert summary["total_income_minor"] == 300


def test_create_equal_and_exact_expenses(
    api_client: TestClient,
    database_session: Session,
) -> None:
    owner, owner_token = register_and_login(api_client, "expense-owner")
    member, member_token = register_and_login(api_client, "expense-member")
    outsider, outsider_token = register_and_login(api_client, "expense-outsider")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    member_headers = {"Authorization": f"Bearer {member_token}"}
    outsider_headers = {"Authorization": f"Bearer {outsider_token}"}

    category_response = api_client.get("/expense-categories")
    assert category_response.status_code == 200
    categories = {item["key"]: item["icon_key"] for item in category_response.json()}
    assert categories["transport"] == "car"
    assert categories["food"] == "utensils"
    assert categories["other"] == "receipt"

    group_response = api_client.post(
        "/groups",
        headers=owner_headers,
        json={"name": "Expense Test Trip", "currency_code": "INR"},
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    invite_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=owner_headers,
        json={"expires_in_days": 1},
    )
    assert invite_response.status_code == 201
    join_response = api_client.post(
        f"/invites/{invite_response.json()['token']}/join",
        headers=member_headers,
    )
    assert join_response.status_code == 200

    empty_balances_response = api_client.get(
        f"/groups/{group_id}/balances",
        headers=owner_headers,
    )
    assert empty_balances_response.status_code == 200
    empty_balances = empty_balances_response.json()
    assert empty_balances["currency_code"] == "INR"
    assert {
        balance["user_id"]: balance["net_balance_minor"] for balance in empty_balances["balances"]
    } == {
        owner["id"]: 0,
        member["id"]: 0,
    }
    empty_suggestions_response = api_client.get(
        f"/groups/{group_id}/settlement-suggestions",
        headers=owner_headers,
    )
    assert empty_suggestions_response.status_code == 200
    assert empty_suggestions_response.json()["settlements"] == []

    assert api_client.get(f"/groups/{group_id}/summary").status_code == 401
    assert (
        api_client.get(
            f"/groups/{group_id}/summary",
            headers=outsider_headers,
        ).status_code
        == 404
    )
    empty_summary_response = api_client.get(
        f"/groups/{group_id}/summary",
        headers=owner_headers,
    )
    assert empty_summary_response.status_code == 200
    assert empty_summary_response.json() == {
        "group_id": group_id,
        "currency_code": "INR",
        "expense_count": 0,
        "total_expenses_minor": 0,
        "income_count": 0,
        "total_income_minor": 0,
        "member_count": 2,
        "current_user": {
            "paid_minor": 0,
            "share_minor": 0,
            "received_income_minor": 0,
            "income_share_minor": 0,
            "net_balance_minor": 0,
        },
        "category_totals": [],
    }

    equal_request = {
        "description": "  Taxi  ",
        "category": "transport",
        "amount_minor": 501,
        "paid_by_user_id": owner["id"],
        "expense_date": "2026-11-01",
        "split": {
            "type": "equal",
            "user_ids": [owner["id"], member["id"]],
        },
    }
    assert api_client.post(f"/groups/{group_id}/expenses", json=equal_request).status_code == 401
    outsider_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=outsider_headers,
        json=equal_request,
    )
    assert outsider_response.status_code == 404

    invalid_payer_request = equal_request | {"paid_by_user_id": outsider["id"]}
    invalid_payer_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=owner_headers,
        json=invalid_payer_request,
    )
    assert invalid_payer_response.status_code == 422

    equal_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=owner_headers,
        json=equal_request,
    )
    assert equal_response.status_code == 201
    equal_expense = equal_response.json()
    assert equal_expense["description"] == "Taxi"
    assert equal_expense["category"] == "transport"
    assert equal_expense["category_icon_key"] == "car"
    assert equal_expense["currency_code"] == "INR"
    assert equal_expense["created_by_user_id"] == owner["id"]
    assert equal_expense["expense_date"] == "2026-11-01"
    assert {split["user_id"]: split["amount_minor"] for split in equal_expense["splits"]} == {
        owner["id"]: 251,
        member["id"]: 250,
    }

    stored_expense = database_session.get(Expense, UUID(equal_expense["id"]))
    assert stored_expense is not None
    assert stored_expense.amount_minor == 501
    assert sum(split.amount_minor for split in stored_expense.splits) == 501

    exact_request = {
        "description": "Tickets",
        "category": "entertainment",
        "amount_minor": 500,
        "paid_by_user_id": member["id"],
        "expense_date": "2026-11-02",
        "split": {
            "type": "exact",
            "shares": [
                {"user_id": owner["id"], "amount_minor": 500},
                {"user_id": member["id"], "amount_minor": 0},
            ],
        },
    }
    exact_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=member_headers,
        json=exact_request,
    )
    assert exact_response.status_code == 201
    exact_expense = exact_response.json()
    assert exact_expense["category"] == "entertainment"
    assert exact_expense["category_icon_key"] == "clapperboard"
    assert {split["user_id"]: split["amount_minor"] for split in exact_expense["splits"]} == {
        owner["id"]: 500,
        member["id"]: 0,
    }

    mismatched_request = exact_request | {
        "split": {
            "type": "exact",
            "shares": [
                {"user_id": owner["id"], "amount_minor": 499},
                {"user_id": member["id"], "amount_minor": 0},
            ],
        }
    }
    mismatched_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=owner_headers,
        json=mismatched_request,
    )
    assert mismatched_response.status_code == 422

    assert api_client.get(f"/groups/{group_id}/expenses").status_code == 401
    outsider_list_response = api_client.get(
        f"/groups/{group_id}/expenses",
        headers=outsider_headers,
    )
    assert outsider_list_response.status_code == 404

    list_response = api_client.get(
        f"/groups/{group_id}/expenses",
        headers=member_headers,
    )
    assert list_response.status_code == 200
    assert [expense["id"] for expense in list_response.json()] == [
        exact_expense["id"],
        equal_expense["id"],
    ]

    summary_response = api_client.get(
        f"/groups/{group_id}/summary",
        headers=owner_headers,
    )
    assert summary_response.status_code == 200
    assert summary_response.json() == {
        "group_id": group_id,
        "currency_code": "INR",
        "expense_count": 2,
        "total_expenses_minor": 1001,
        "income_count": 0,
        "total_income_minor": 0,
        "member_count": 2,
        "current_user": {
            "paid_minor": 501,
            "share_minor": 751,
            "received_income_minor": 0,
            "income_share_minor": 0,
            "net_balance_minor": -250,
        },
        "category_totals": [
            {
                "category": "transport",
                "category_icon_key": "car",
                "amount_minor": 501,
            },
            {
                "category": "entertainment",
                "category_icon_key": "clapperboard",
                "amount_minor": 500,
            },
        ],
    }

    name_search_response = api_client.get(
        f"/groups/{group_id}/expenses?search=TICK",
        headers=owner_headers,
    )
    assert name_search_response.status_code == 200
    assert [expense["id"] for expense in name_search_response.json()] == [exact_expense["id"]]

    category_search_response = api_client.get(
        f"/groups/{group_id}/expenses?search=trans",
        headers=owner_headers,
    )
    assert category_search_response.status_code == 200
    assert [expense["id"] for expense in category_search_response.json()] == [equal_expense["id"]]

    category_filter_response = api_client.get(
        f"/groups/{group_id}/expenses?category=transport",
        headers=owner_headers,
    )
    assert category_filter_response.status_code == 200
    assert [expense["id"] for expense in category_filter_response.json()] == [equal_expense["id"]]

    combined_filter_response = api_client.get(
        f"/groups/{group_id}/expenses?search=tax&category=entertainment",
        headers=owner_headers,
    )
    assert combined_filter_response.status_code == 200
    assert combined_filter_response.json() == []
    assert (
        api_client.get(
            f"/groups/{group_id}/expenses?category=unknown",
            headers=owner_headers,
        ).status_code
        == 422
    )

    paginated_response = api_client.get(
        f"/groups/{group_id}/expenses?limit=1&offset=1",
        headers=owner_headers,
    )
    assert paginated_response.status_code == 200
    assert [expense["id"] for expense in paginated_response.json()] == [equal_expense["id"]]
    assert (
        api_client.get(
            f"/groups/{group_id}/expenses?limit=0",
            headers=owner_headers,
        ).status_code
        == 422
    )

    detail_response = api_client.get(
        f"/groups/{group_id}/expenses/{equal_expense['id']}",
        headers=member_headers,
    )
    assert detail_response.status_code == 200
    assert detail_response.json() == equal_expense
    assert (
        api_client.get(
            f"/groups/{group_id}/expenses/{uuid4()}",
            headers=owner_headers,
        ).status_code
        == 404
    )
    assert (
        api_client.get(
            f"/groups/{group_id}/expenses/{equal_expense['id']}",
            headers=outsider_headers,
        ).status_code
        == 404
    )

    forbidden_update = api_client.patch(
        f"/groups/{group_id}/expenses/{equal_expense['id']}",
        headers=member_headers,
        json={"description": "Not allowed"},
    )
    assert forbidden_update.status_code == 403
    assert (
        api_client.patch(
            f"/groups/{group_id}/expenses/{equal_expense['id']}",
            headers=owner_headers,
            json={},
        ).status_code
        == 422
    )

    creator_update = api_client.patch(
        f"/groups/{group_id}/expenses/{exact_expense['id']}",
        headers=member_headers,
        json={"description": "Train tickets", "category": "travel"},
    )
    assert creator_update.status_code == 200
    assert creator_update.json()["description"] == "Train tickets"
    assert creator_update.json()["category"] == "travel"
    assert creator_update.json()["category_icon_key"] == "plane"

    mismatched_update = api_client.patch(
        f"/groups/{group_id}/expenses/{exact_expense['id']}",
        headers=owner_headers,
        json={"amount_minor": 503},
    )
    assert mismatched_update.status_code == 422

    owner_update = api_client.patch(
        f"/groups/{group_id}/expenses/{exact_expense['id']}",
        headers=owner_headers,
        json={
            "amount_minor": 503,
            "paid_by_user_id": owner["id"],
            "expense_date": "2026-11-03",
            "split": {
                "type": "equal",
                "user_ids": [owner["id"], member["id"]],
            },
        },
    )
    assert owner_update.status_code == 200
    updated_expense = owner_update.json()
    assert updated_expense["amount_minor"] == 503
    assert updated_expense["paid_by_user_id"] == owner["id"]
    assert updated_expense["created_by_user_id"] == member["id"]
    assert updated_expense["expense_date"] == "2026-11-03"
    assert {split["user_id"]: split["amount_minor"] for split in updated_expense["splits"]} == {
        owner["id"]: 252,
        member["id"]: 251,
    }

    forbidden_delete = api_client.delete(
        f"/groups/{group_id}/expenses/{equal_expense['id']}",
        headers=member_headers,
    )
    assert forbidden_delete.status_code == 403
    delete_response = api_client.delete(
        f"/groups/{group_id}/expenses/{exact_expense['id']}",
        headers=owner_headers,
    )
    assert delete_response.status_code == 204
    assert (
        api_client.get(
            f"/groups/{group_id}/expenses/{exact_expense['id']}",
            headers=owner_headers,
        ).status_code
        == 404
    )
    deleted_split_count = database_session.scalar(
        select(func.count())
        .select_from(ExpenseSplit)
        .where(ExpenseSplit.expense_id == UUID(exact_expense["id"]))
    )
    assert deleted_split_count == 0

    creator_settlement_response = api_client.post(
        f"/groups/{group_id}/settlements",
        headers=member_headers,
        json={
            "paid_by_user_id": member["id"],
            "received_by_user_id": owner["id"],
            "amount_minor": 100,
            "settlement_date": "2026-11-03",
        },
    )
    assert creator_settlement_response.status_code == 201
    creator_delete_response = api_client.delete(
        f"/groups/{group_id}/settlements/{creator_settlement_response.json()['id']}",
        headers=member_headers,
    )
    assert creator_delete_response.status_code == 204
    assert database_session.get(Settlement, UUID(creator_settlement_response.json()["id"])) is None

    membership = database_session.scalar(
        select(GroupMember).where(
            GroupMember.group_id == UUID(group_id),
            GroupMember.user_id == UUID(member["id"]),
        )
    )
    assert membership is not None
    membership.status = MembershipStatus.LEFT
    membership.left_at = datetime.now(UTC)
    database_session.commit()

    inactive_member_response = api_client.post(
        f"/groups/{group_id}/expenses",
        headers=owner_headers,
        json=equal_request,
    )
    assert inactive_member_response.status_code == 422
    assert (
        api_client.get(
            f"/groups/{group_id}/expenses",
            headers=member_headers,
        ).status_code
        == 404
    )
    assert api_client.get(f"/groups/{group_id}/balances").status_code == 401
    assert (
        api_client.get(
            f"/groups/{group_id}/balances",
            headers=member_headers,
        ).status_code
        == 404
    )
    assert (
        api_client.get(
            f"/groups/{group_id}/balances",
            headers=outsider_headers,
        ).status_code
        == 404
    )

    balances_response = api_client.get(
        f"/groups/{group_id}/balances",
        headers=owner_headers,
    )
    assert balances_response.status_code == 200
    balances = {balance["user_id"]: balance for balance in balances_response.json()["balances"]}
    assert balances[owner["id"]] == {
        "user_id": owner["id"],
        "display_name": owner["display_name"],
        "avatar_initials": "EU",
        "avatar_url": None,
        "membership_status": "active",
        "total_paid_minor": 501,
        "total_owed_minor": 251,
        "total_received_income_minor": 0,
        "total_income_share_minor": 0,
        "total_settled_out_minor": 0,
        "total_settled_in_minor": 0,
        "net_balance_minor": 250,
    }
    assert balances[member["id"]] == {
        "user_id": member["id"],
        "display_name": member["display_name"],
        "avatar_initials": "EU",
        "avatar_url": None,
        "membership_status": "left",
        "total_paid_minor": 0,
        "total_owed_minor": 250,
        "total_received_income_minor": 0,
        "total_income_share_minor": 0,
        "total_settled_out_minor": 0,
        "total_settled_in_minor": 0,
        "net_balance_minor": -250,
    }
    assert sum(balance["net_balance_minor"] for balance in balances.values()) == 0

    assert api_client.get(f"/groups/{group_id}/settlement-suggestions").status_code == 401
    assert (
        api_client.get(
            f"/groups/{group_id}/settlement-suggestions",
            headers=member_headers,
        ).status_code
        == 404
    )
    assert (
        api_client.get(
            f"/groups/{group_id}/settlement-suggestions",
            headers=outsider_headers,
        ).status_code
        == 404
    )
    suggestions_response = api_client.get(
        f"/groups/{group_id}/settlement-suggestions",
        headers=owner_headers,
    )
    assert suggestions_response.status_code == 200
    assert suggestions_response.json() == {
        "group_id": group_id,
        "currency_code": "INR",
        "settlements": [
            {
                "from_user_id": member["id"],
                "to_user_id": owner["id"],
                "amount_minor": 250,
            }
        ],
    }

    settlement_request = {
        "paid_by_user_id": member["id"],
        "received_by_user_id": owner["id"],
        "amount_minor": 250,
        "settlement_date": "2026-11-04",
        "note": "  Paid by bank transfer  ",
    }
    overpayment_response = api_client.post(
        f"/groups/{group_id}/settlements",
        headers=owner_headers,
        json=settlement_request | {"amount_minor": 251},
    )
    assert overpayment_response.status_code == 422
    assert (
        api_client.post(
            f"/groups/{group_id}/settlements",
            headers=member_headers,
            json=settlement_request,
        ).status_code
        == 404
    )
    assert (
        api_client.post(
            f"/groups/{group_id}/settlements",
            headers=outsider_headers,
            json=settlement_request,
        ).status_code
        == 404
    )

    create_settlement_response = api_client.post(
        f"/groups/{group_id}/settlements",
        headers=owner_headers,
        json=settlement_request,
    )
    assert create_settlement_response.status_code == 201
    recorded_settlement = create_settlement_response.json()
    assert recorded_settlement["created_by_user_id"] == owner["id"]
    assert recorded_settlement["currency_code"] == "INR"
    assert recorded_settlement["note"] == "Paid by bank transfer"
    assert database_session.get(Settlement, UUID(recorded_settlement["id"])) is not None

    assert api_client.get(f"/groups/{group_id}/settlements").status_code == 401
    settlement_history_response = api_client.get(
        f"/groups/{group_id}/settlements",
        headers=owner_headers,
    )
    assert settlement_history_response.status_code == 200
    assert settlement_history_response.json() == [recorded_settlement]

    settled_balances_response = api_client.get(
        f"/groups/{group_id}/balances",
        headers=owner_headers,
    )
    assert settled_balances_response.status_code == 200
    settled_balances = {
        balance["user_id"]: balance for balance in settled_balances_response.json()["balances"]
    }
    assert settled_balances[owner["id"]]["total_settled_in_minor"] == 250
    assert settled_balances[owner["id"]]["net_balance_minor"] == 0
    assert settled_balances[member["id"]]["total_settled_out_minor"] == 250
    assert settled_balances[member["id"]]["net_balance_minor"] == 0

    settled_summary_response = api_client.get(
        f"/groups/{group_id}/summary",
        headers=owner_headers,
    )
    assert settled_summary_response.status_code == 200
    assert settled_summary_response.json()["member_count"] == 1
    assert settled_summary_response.json()["current_user"] == {
        "paid_minor": 501,
        "share_minor": 251,
        "received_income_minor": 0,
        "income_share_minor": 0,
        "net_balance_minor": 0,
    }

    settled_suggestions_response = api_client.get(
        f"/groups/{group_id}/settlement-suggestions",
        headers=owner_headers,
    )
    assert settled_suggestions_response.status_code == 200
    assert settled_suggestions_response.json()["settlements"] == []
    duplicate_payment_response = api_client.post(
        f"/groups/{group_id}/settlements",
        headers=owner_headers,
        json=settlement_request,
    )
    assert duplicate_payment_response.status_code == 422

    rejoin_invite_response = api_client.post(
        f"/groups/{group_id}/invites",
        headers=owner_headers,
        json={"expires_in_days": 1},
    )
    assert rejoin_invite_response.status_code == 201
    rejoin_response = api_client.post(
        f"/invites/{rejoin_invite_response.json()['token']}/join",
        headers=member_headers,
    )
    assert rejoin_response.status_code == 200
    forbidden_settlement_delete = api_client.delete(
        f"/groups/{group_id}/settlements/{recorded_settlement['id']}",
        headers=member_headers,
    )
    assert forbidden_settlement_delete.status_code == 403
    assert (
        api_client.delete(
            f"/groups/{group_id}/settlements/{recorded_settlement['id']}",
            headers=outsider_headers,
        ).status_code
        == 404
    )

    owner_delete_settlement = api_client.delete(
        f"/groups/{group_id}/settlements/{recorded_settlement['id']}",
        headers=owner_headers,
    )
    assert owner_delete_settlement.status_code == 204
    assert (
        api_client.delete(
            f"/groups/{group_id}/settlements/{recorded_settlement['id']}",
            headers=owner_headers,
        ).status_code
        == 404
    )
    assert (
        api_client.get(
            f"/groups/{group_id}/settlements",
            headers=owner_headers,
        ).json()
        == []
    )

    restored_balances_response = api_client.get(
        f"/groups/{group_id}/balances",
        headers=owner_headers,
    )
    restored_balances = {
        balance["user_id"]: balance for balance in restored_balances_response.json()["balances"]
    }
    assert restored_balances[owner["id"]]["net_balance_minor"] == 250
    assert restored_balances[member["id"]]["net_balance_minor"] == -250
    assert restored_balances[owner["id"]]["total_settled_in_minor"] == 0
    assert restored_balances[member["id"]]["total_settled_out_minor"] == 0
    restored_suggestions_response = api_client.get(
        f"/groups/{group_id}/settlement-suggestions",
        headers=owner_headers,
    )
    assert restored_suggestions_response.json()["settlements"] == [
        {
            "from_user_id": member["id"],
            "to_user_id": owner["id"],
            "amount_minor": 250,
        }
    ]
    assert (
        database_session.scalar(
            select(func.count())
            .select_from(Expense)
            .where(Expense.group_id == UUID(group_id))
        )
        == 1
    )

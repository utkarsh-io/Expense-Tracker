import pytest

from app.domain.settlements import UnbalancedBalancesError, suggest_settlements


def test_suggests_transfers_from_debtors_to_creditor() -> None:
    transfers = suggest_settlements(
        {
            "alice": 700,
            "bob": -500,
            "charlie": -200,
        }
    )

    assert [
        (transfer.from_member_id, transfer.to_member_id, transfer.amount_minor)
        for transfer in transfers
    ] == [
        ("bob", "alice", 500),
        ("charlie", "alice", 200),
    ]


def test_matches_multiple_debtors_and_creditors_deterministically() -> None:
    transfers = suggest_settlements(
        {
            "alice": 400,
            "bob": 300,
            "charlie": -500,
            "diana": -200,
        }
    )

    assert [
        (transfer.from_member_id, transfer.to_member_id, transfer.amount_minor)
        for transfer in transfers
    ] == [
        ("charlie", "alice", 400),
        ("charlie", "bob", 100),
        ("diana", "bob", 200),
    ]


def test_returns_no_transfers_when_everyone_is_settled() -> None:
    assert suggest_settlements({"alice": 0, "bob": 0}) == []
    assert suggest_settlements({}) == []


def test_rejects_balances_that_do_not_sum_to_zero() -> None:
    with pytest.raises(UnbalancedBalancesError, match="sum to zero"):
        suggest_settlements({"alice": 100, "bob": -99})

import pytest

from app.domain.balances import ExpenseEntry, calculate_balances
from app.domain.exceptions import InvalidMembersError, SplitTotalMismatchError


def test_calculates_balances_for_one_expense() -> None:
    expense = ExpenseEntry(
        amount_minor=900,
        paid_by_member_id="alice",
        shares={"alice": 300, "bob": 300, "carol": 300},
    )

    assert calculate_balances([expense]) == {
        "alice": 600,
        "bob": -300,
        "carol": -300,
    }


def test_nets_balances_across_multiple_expenses() -> None:
    expenses = [
        ExpenseEntry(
            amount_minor=900,
            paid_by_member_id="alice",
            shares={"alice": 300, "bob": 300, "carol": 300},
        ),
        ExpenseEntry(
            amount_minor=600,
            paid_by_member_id="bob",
            shares={"bob": 300, "carol": 300},
        ),
    ]

    assert calculate_balances(expenses) == {
        "alice": 600,
        "bob": 0,
        "carol": -600,
    }


def test_supports_payer_who_does_not_share_the_expense() -> None:
    expense = ExpenseEntry(
        amount_minor=500,
        paid_by_member_id="alice",
        shares={"bob": 500},
    )

    assert calculate_balances([expense]) == {"alice": 500, "bob": -500}


def test_member_paying_only_for_themselves_has_zero_balance() -> None:
    expense = ExpenseEntry(
        amount_minor=425,
        paid_by_member_id="alice",
        shares={"alice": 425},
    )

    assert calculate_balances([expense]) == {"alice": 0}


def test_income_reverses_the_normal_expense_balance_direction() -> None:
    income = ExpenseEntry(
        amount_minor=300,
        paid_by_member_id="alice",
        shares={"alice": 100, "bob": 100, "carol": 100},
        transaction_type="income",
    )

    assert calculate_balances([income]) == {
        "alice": -200,
        "bob": 100,
        "carol": 100,
    }


def test_empty_expense_collection_has_no_balances() -> None:
    assert calculate_balances([]) == {}


def test_balances_always_sum_to_zero() -> None:
    expense = ExpenseEntry(
        amount_minor=1000,
        paid_by_member_id="alice",
        shares={"alice": 334, "bob": 333, "carol": 333},
    )

    balances = calculate_balances([expense])

    assert sum(balances.values()) == 0


def test_calculates_balances_when_rounding_produces_a_zero_share() -> None:
    expense = ExpenseEntry(
        amount_minor=5,
        paid_by_member_id="alice",
        shares={
            "alice": 1,
            "bob": 1,
            "carol": 1,
            "dave": 1,
            "erin": 1,
            "frank": 0,
        },
    )

    assert calculate_balances([expense]) == {
        "alice": 4,
        "bob": -1,
        "carol": -1,
        "dave": -1,
        "erin": -1,
        "frank": 0,
    }


@pytest.mark.parametrize("payer_id", ["", "   ", None])
def test_rejects_invalid_payer_id(payer_id: object) -> None:
    expense = ExpenseEntry(
        amount_minor=100,
        paid_by_member_id=payer_id,  # type: ignore[arg-type]
        shares={"alice": 100},
    )

    with pytest.raises(InvalidMembersError, match="payer ID"):
        calculate_balances([expense])


def test_rejects_expense_whose_shares_do_not_match_total() -> None:
    expense = ExpenseEntry(
        amount_minor=100,
        paid_by_member_id="alice",
        shares={"alice": 60, "bob": 30},
    )

    with pytest.raises(SplitTotalMismatchError):
        calculate_balances([expense])

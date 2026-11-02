import pytest

from app.domain.exceptions import (
    InvalidAmountError,
    InvalidMembersError,
    SplitTotalMismatchError,
)
from app.domain.splitting import split_by_weights, split_equally, validate_exact_split


def test_split_equally_when_amount_divides_evenly() -> None:
    result = split_equally(900, ["alice", "bob", "carol"])

    assert result == {"alice": 300, "bob": 300, "carol": 300}


def test_split_equally_assigns_remainder_in_member_order() -> None:
    result = split_equally(1000, ["alice", "bob", "carol"])

    assert result == {"alice": 334, "bob": 333, "carol": 333}
    assert sum(result.values()) == 1000


def test_split_equally_between_one_member() -> None:
    assert split_equally(425, ["alice"]) == {"alice": 425}


@pytest.mark.parametrize("amount_minor", [0, -1, 10.5, True])
def test_split_equally_rejects_invalid_amount(amount_minor: object) -> None:
    with pytest.raises(InvalidAmountError):
        split_equally(amount_minor, ["alice"])  # type: ignore[arg-type]


def test_split_equally_rejects_empty_member_list() -> None:
    with pytest.raises(InvalidMembersError, match="at least one"):
        split_equally(100, [])


def test_split_equally_rejects_duplicate_members() -> None:
    with pytest.raises(InvalidMembersError, match="more than once"):
        split_equally(100, ["alice", "alice"])


@pytest.mark.parametrize("member_id", ["", "   ", None])
def test_split_equally_rejects_invalid_member_id(member_id: object) -> None:
    with pytest.raises(InvalidMembersError, match="non-empty string"):
        split_equally(100, [member_id])  # type: ignore[list-item]


def test_split_equally_allows_zero_shares_when_amount_is_smaller_than_member_count() -> None:
    result = split_equally(5, ["alice", "bob", "carol", "dave", "erin", "frank"])

    assert result == {
        "alice": 1,
        "bob": 1,
        "carol": 1,
        "dave": 1,
        "erin": 1,
        "frank": 0,
    }
    assert sum(result.values()) == 5


def test_validate_exact_split_accepts_matching_shares() -> None:
    validate_exact_split(1000, {"alice": 700, "bob": 300})


def test_validate_exact_split_accepts_zero_share() -> None:
    validate_exact_split(5, {"alice": 5, "bob": 0})


def test_validate_exact_split_rejects_mismatched_total() -> None:
    with pytest.raises(SplitTotalMismatchError, match="total 900, expected 1000"):
        validate_exact_split(1000, {"alice": 600, "bob": 300})


@pytest.mark.parametrize("share", [-10, 10.5, True])
def test_validate_exact_split_rejects_invalid_share(share: object) -> None:
    with pytest.raises(InvalidAmountError, match="non-negative integer"):
        validate_exact_split(100, {"alice": share})  # type: ignore[dict-item]


def test_validate_exact_split_rejects_empty_shares() -> None:
    with pytest.raises(InvalidMembersError, match="at least one"):
        validate_exact_split(100, {})


def test_split_by_weights_uses_largest_remainder() -> None:
    result = split_by_weights(100, {"alice": 1, "bob": 2})

    assert result == {"alice": 33, "bob": 67}
    assert sum(result.values()) == 100


def test_split_by_weights_uses_input_order_to_break_remainder_ties() -> None:
    result = split_by_weights(5, {"alice": 1, "bob": 1, "carol": 1})

    assert result == {"alice": 2, "bob": 2, "carol": 1}


def test_split_by_weights_can_produce_zero_minor_unit_shares() -> None:
    result = split_by_weights(1, {"alice": 1, "bob": 1})

    assert result == {"alice": 1, "bob": 0}


@pytest.mark.parametrize("weight", [0, -1, 1.5, True])
def test_split_by_weights_rejects_invalid_weights(weight: object) -> None:
    with pytest.raises(InvalidAmountError, match="positive integer"):
        split_by_weights(100, {"alice": weight})  # type: ignore[dict-item]


def test_split_by_weights_rejects_empty_weights() -> None:
    with pytest.raises(InvalidMembersError, match="at least one"):
        split_by_weights(100, {})

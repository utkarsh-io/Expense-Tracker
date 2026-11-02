"""Rules for dividing an expense between group members."""

from collections.abc import Mapping, Sequence

from app.domain.exceptions import (
    InvalidAmountError,
    InvalidMembersError,
    SplitTotalMismatchError,
)


def split_equally(amount_minor: int, member_ids: Sequence[str]) -> dict[str, int]:
    """Split an amount equally, assigning remainder units in input order.

    Amounts use the currency's minor unit, such as paise for INR or cents for
    USD. Input order makes remainder allocation predictable and repeatable.
    """
    _validate_amount(amount_minor)
    members = _validate_member_ids(member_ids)

    base_share, remainder = divmod(amount_minor, len(members))
    return {
        member_id: base_share + (1 if index < remainder else 0)
        for index, member_id in enumerate(members)
    }


def validate_exact_split(amount_minor: int, shares: Mapping[str, int]) -> None:
    """Validate that non-negative exact shares add up to the expense amount."""
    _validate_amount(amount_minor)

    if not shares:
        raise InvalidMembersError("An expense must include at least one member.")

    _validate_member_ids(tuple(shares))

    for member_id, share in shares.items():
        if not _is_integer(share) or share < 0:
            raise InvalidAmountError(
                f"Share for member {member_id!r} must be a non-negative integer."
            )

    actual_total = sum(shares.values())
    if actual_total != amount_minor:
        raise SplitTotalMismatchError(
            f"Exact shares total {actual_total}, expected {amount_minor}."
        )


def split_by_weights(amount_minor: int, weights: Mapping[str, int]) -> dict[str, int]:
    """Split an amount proportionally using positive integer weights.

    Fractional minor units are assigned by largest remainder. Mapping order is
    the deterministic tie-breaker when fractional remainders are equal.
    """
    _validate_amount(amount_minor)
    if not weights:
        raise InvalidMembersError("An expense must include at least one member.")
    _validate_member_ids(tuple(weights))
    if any(not _is_integer(weight) or weight <= 0 for weight in weights.values()):
        raise InvalidAmountError("Every split weight must be a positive integer.")

    total_weight = sum(weights.values())
    amounts: dict[str, int] = {}
    remainders: list[tuple[int, int, str]] = []
    for index, (member_id, weight) in enumerate(weights.items()):
        share, remainder = divmod(amount_minor * weight, total_weight)
        amounts[member_id] = share
        remainders.append((remainder, index, member_id))

    units_left = amount_minor - sum(amounts.values())
    for _, _, member_id in sorted(remainders, key=lambda item: (-item[0], item[1]))[:units_left]:
        amounts[member_id] += 1
    return amounts


def _validate_amount(amount_minor: int) -> None:
    if not _is_integer(amount_minor) or amount_minor <= 0:
        raise InvalidAmountError("Amount must be a positive integer in minor units.")


def _validate_member_ids(member_ids: Sequence[str]) -> tuple[str, ...]:
    members = tuple(member_ids)

    if not members:
        raise InvalidMembersError("An expense must include at least one member.")

    if any(not isinstance(member_id, str) or not member_id.strip() for member_id in members):
        raise InvalidMembersError("Every member ID must be a non-empty string.")

    if len(set(members)) != len(members):
        raise InvalidMembersError("A member cannot appear more than once in a split.")

    return members


def _is_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)

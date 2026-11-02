"""Calculate each member's net position from group expenses."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from app.domain.exceptions import InvalidMembersError
from app.domain.splitting import validate_exact_split


@dataclass(frozen=True, slots=True)
class ExpenseEntry:
    """The financial information needed to calculate balances for one expense."""

    amount_minor: int
    paid_by_member_id: str
    shares: Mapping[str, int]
    transaction_type: str = "expense"


def calculate_balances(expenses: Iterable[ExpenseEntry]) -> dict[str, int]:
    """Return each involved member's net balance in minor currency units.

    A positive balance means the member should receive money. A negative
    balance means the member owes money. Each expense credits its payer with
    the total amount and debits every included member by their share.
    """
    balances: dict[str, int] = {}

    for expense in expenses:
        _validate_payer_id(expense.paid_by_member_id)
        validate_exact_split(expense.amount_minor, expense.shares)

        if expense.transaction_type not in {"expense", "income"}:
            raise ValueError("The transaction type must be expense or income.")
        direction = 1 if expense.transaction_type == "expense" else -1
        payer_id = expense.paid_by_member_id
        balances[payer_id] = balances.get(payer_id, 0) + direction * expense.amount_minor

        for member_id, share in expense.shares.items():
            balances[member_id] = balances.get(member_id, 0) - direction * share

    return balances


def _validate_payer_id(member_id: str) -> None:
    if not isinstance(member_id, str) or not member_id.strip():
        raise InvalidMembersError("The payer ID must be a non-empty string.")

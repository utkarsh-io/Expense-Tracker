"""Create deterministic payment suggestions from member net balances."""

from collections.abc import Mapping
from dataclasses import dataclass


class UnbalancedBalancesError(ValueError):
    """Raised when the supplied net balances do not sum to zero."""


@dataclass(frozen=True, slots=True)
class SettlementTransfer:
    from_member_id: str
    to_member_id: str
    amount_minor: int


def suggest_settlements(balances: Mapping[str, int]) -> list[SettlementTransfer]:
    """Match debtors to creditors using a deterministic largest-first strategy."""
    if sum(balances.values()) != 0:
        raise UnbalancedBalancesError("Net balances must sum to zero.")

    creditors = sorted(
        ([member_id, balance] for member_id, balance in balances.items() if balance > 0),
        key=lambda item: (-item[1], item[0]),
    )
    debtors = sorted(
        ([member_id, -balance] for member_id, balance in balances.items() if balance < 0),
        key=lambda item: (-item[1], item[0]),
    )

    transfers: list[SettlementTransfer] = []
    debtor_index = 0
    creditor_index = 0
    while debtor_index < len(debtors) and creditor_index < len(creditors):
        debtor_id, debt = debtors[debtor_index]
        creditor_id, credit = creditors[creditor_index]
        amount = min(debt, credit)

        transfers.append(
            SettlementTransfer(
                from_member_id=str(debtor_id),
                to_member_id=str(creditor_id),
                amount_minor=amount,
            )
        )
        debtors[debtor_index][1] -= amount
        creditors[creditor_index][1] -= amount

        if debtors[debtor_index][1] == 0:
            debtor_index += 1
        if creditors[creditor_index][1] == 0:
            creditor_index += 1

    return transfers

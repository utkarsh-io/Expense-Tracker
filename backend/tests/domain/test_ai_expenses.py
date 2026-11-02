from datetime import date
from decimal import Decimal
from uuid import uuid4

from app.models.enums import ExpenseCategory, TransactionType
from app.schemas.expenses import EqualSplitRequest, ExactSplitRequest
from app.services.ai_expenses import (
    AIAllocation,
    AIExpenseExtraction,
    ExpenseParsingContext,
    ExpenseParsingMember,
    build_expense_draft,
)


def _context() -> ExpenseParsingContext:
    current_user_id = uuid4()
    return ExpenseParsingContext(
        currency_code="INR",
        today=date(2026, 11, 2),
        current_user_id=current_user_id,
        members=[
            ExpenseParsingMember(user_id=current_user_id, display_name="Alex Morgan"),
            ExpenseParsingMember(user_id=uuid4(), display_name="Ravi Kumar"),
        ],
    )


def test_builds_equal_draft_and_applies_safe_defaults() -> None:
    context = _context()
    extraction = AIExpenseExtraction(
        description="Dinner",
        category=ExpenseCategory.FOOD,
        amount_minor=180000,
    )

    draft = build_expense_draft(extraction, context)

    assert draft.description == "Dinner"
    assert draft.amount_minor == 180000
    assert draft.paid_by_user_id == context.current_user_id
    assert draft.expense_date == context.today
    assert isinstance(draft.split, EqualSplitRequest)
    assert set(draft.split.user_ids) == {member.user_id for member in context.members}
    assert draft.missing_fields == []
    assert draft.requires_confirmation is True


def test_builds_valid_exact_split() -> None:
    context = _context()
    extraction = AIExpenseExtraction(
        description="Taxi",
        category=ExpenseCategory.TRANSPORT,
        amount_minor=90000,
        split_type="exact",
        allocations=[
            AIAllocation(user_id=context.members[0].user_id, value=Decimal(60000)),
            AIAllocation(user_id=context.members[1].user_id, value=Decimal(30000)),
        ],
    )

    draft = build_expense_draft(extraction, context)

    assert isinstance(draft.split, ExactSplitRequest)
    assert [share.amount_minor for share in draft.split.shares] == [60000, 30000]
    assert draft.missing_fields == []


def test_preserves_income_type_in_ai_draft() -> None:
    context = _context().model_copy(
        update={"intended_transaction_type": TransactionType.INCOME}
    )
    extraction = AIExpenseExtraction(
        description="Hotel refund",
        category=ExpenseCategory.ACCOMMODATION,
        amount_minor=90000,
    )

    draft = build_expense_draft(extraction, context)

    assert draft.transaction_type == TransactionType.INCOME


def test_rejects_incomplete_or_invalid_model_values() -> None:
    context = _context()
    unknown_user_id = uuid4()
    extraction = AIExpenseExtraction(
        amount_minor=-1,
        paid_by_user_id=unknown_user_id,
        split_type="percentage",
        allocations=[AIAllocation(user_id=unknown_user_id, value=Decimal(100))],
    )

    draft = build_expense_draft(extraction, context)

    assert draft.description is None
    assert draft.amount_minor is None
    assert draft.paid_by_user_id == context.current_user_id
    assert draft.split is None
    assert draft.missing_fields == ["description", "amount", "split"]

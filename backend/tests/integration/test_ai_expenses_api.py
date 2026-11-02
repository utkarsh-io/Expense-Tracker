from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.models.enums import ExpenseCategory
from app.services.ai_expenses import (
    AIAllocation,
    AIAudioExpenseExtraction,
    AIExpenseExtraction,
    ExpenseParsingContext,
    get_expense_parser,
)
from tests.integration.helpers import register_and_login


class FakeExpenseParser:
    def parse(self, text: str, context: ExpenseParsingContext) -> AIExpenseExtraction:
        assert text == "I paid 1800 for dinner yesterday"
        return AIExpenseExtraction(
            description="Dinner",
            category=ExpenseCategory.FOOD,
            amount_minor=180000,
            paid_by_user_id=context.current_user_id,
            expense_date=context.today,
            split_type="equal",
            allocations=[AIAllocation(user_id=context.current_user_id)],
            assumptions=["The expense was split equally."],
        )

    def parse_audio(
        self,
        audio: bytes,
        mime_type: str,
        context: ExpenseParsingContext,
    ) -> AIAudioExpenseExtraction:
        assert audio == b"short-audio-recording"
        assert mime_type == "audio/webm"
        return AIAudioExpenseExtraction(
            transcript="I paid 500 rupees for lunch today",
            description="Lunch",
            category=ExpenseCategory.FOOD,
            amount_minor=50000,
            paid_by_user_id=context.current_user_id,
            expense_date=context.today,
            split_type="equal",
            allocations=[AIAllocation(user_id=context.current_user_id)],
        )

    def parse_image(
        self,
        image: bytes,
        mime_type: str,
        instruction: str,
        context: ExpenseParsingContext,
    ) -> AIExpenseExtraction:
        assert image.startswith(b"\x89PNG")
        assert mime_type == "image/png"
        assert instruction == "I paid; split with everyone"
        return AIExpenseExtraction(
            transaction_type="expense",
            description="Receipt total",
            category=ExpenseCategory.FOOD,
            amount_minor=120000,
            paid_by_user_id=context.current_user_id,
            expense_date=context.today,
            split_type="equal",
            allocations=[AIAllocation(user_id=item.user_id) for item in context.members],
        )


def test_parse_natural_language_expense_without_creating_it(api_client: TestClient) -> None:
    _, token = register_and_login(api_client, "ai-expense")
    headers = {"Authorization": f"Bearer {token}"}
    group_response = api_client.post(
        "/groups",
        headers=headers,
        json={"name": "AI Trip", "currency_code": "INR"},
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    app.dependency_overrides[get_expense_parser] = lambda: FakeExpenseParser()
    response = api_client.post(
        f"/groups/{group_id}/expenses/ai/parse",
        headers=headers,
        json={"text": "I paid 1800 for dinner yesterday"},
    )

    assert response.status_code == 200
    draft = response.json()
    assert draft["description"] == "Dinner"
    assert draft["category"] == "food"
    assert draft["amount_minor"] == 180000
    assert draft["split"]["type"] == "equal"
    assert draft["requires_confirmation"] is True
    assert api_client.get(f"/groups/{group_id}/expenses", headers=headers).json() == []


def test_parse_spoken_expense_without_storing_audio_or_creating_it(
    api_client: TestClient,
) -> None:
    _, token = register_and_login(api_client, "voice-expense")
    headers = {"Authorization": f"Bearer {token}"}
    group_response = api_client.post(
        "/groups",
        headers=headers,
        json={"name": "Voice Trip", "currency_code": "INR"},
    )
    group_id = group_response.json()["id"]

    app.dependency_overrides[get_expense_parser] = lambda: FakeExpenseParser()
    response = api_client.post(
        f"/groups/{group_id}/expenses/ai/parse-audio",
        headers=headers,
        files={"audio": ("expense.webm", b"short-audio-recording", "audio/webm")},
    )

    assert response.status_code == 200
    draft = response.json()
    assert draft["transcript"] == "I paid 500 rupees for lunch today"
    assert draft["description"] == "Lunch"
    assert draft["amount_minor"] == 50000
    assert draft["requires_confirmation"] is True
    assert api_client.get(f"/groups/{group_id}/expenses", headers=headers).json() == []


def test_rejects_unsupported_voice_recording(api_client: TestClient) -> None:
    _, token = register_and_login(api_client, "voice-format")
    headers = {"Authorization": f"Bearer {token}"}
    group_id = api_client.post(
        "/groups",
        headers=headers,
        json={"name": "Voice Trip", "currency_code": "INR"},
    ).json()["id"]

    response = api_client.post(
        f"/groups/{group_id}/expenses/ai/parse-audio",
        headers=headers,
        files={"audio": ("expense.txt", b"not audio", "text/plain")},
    )

    assert response.status_code == 415


def test_parse_receipt_image_without_creating_expense(api_client: TestClient) -> None:
    _, token = register_and_login(api_client, "image-expense")
    headers = {"Authorization": f"Bearer {token}"}
    group_id = api_client.post(
        "/groups",
        headers=headers,
        json={"name": "Receipt Trip", "currency_code": "INR"},
    ).json()["id"]
    buffer = BytesIO()
    Image.new("RGB", (20, 20), "white").save(buffer, "PNG")

    app.dependency_overrides[get_expense_parser] = lambda: FakeExpenseParser()
    response = api_client.post(
        f"/groups/{group_id}/expenses/ai/parse-image",
        headers=headers,
        data={"instruction": "I paid; split with everyone", "transaction_type": "expense"},
        files={"image": ("receipt.png", buffer.getvalue(), "image/png")},
    )

    assert response.status_code == 200
    assert response.json()["description"] == "Receipt total"
    assert response.json()["amount_minor"] == 120000
    assert api_client.get(f"/groups/{group_id}/expenses", headers=headers).json() == []

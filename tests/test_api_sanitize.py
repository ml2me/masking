from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_sanitize_masks_acceptance_examples():
    examples = [
        "Напиши письмо Ивану Петрову на user@example.test",
        "Напиши Ивану на user@example.test",
        "Позвони клиенту +7 000 000-00-00 завтра",
        "Паспорт клиента: 4510 123456",
        "ИНН: 771234567890",
        "СНИЛС: 123-456-789 00",
        "Card number: 4242 4242 4242 4242",
        "John Smith asked to email user@example.test",
        "John asked to email user@example.test",
    ]

    for index, text in enumerate(examples):
        response = client.post("/sanitize", json={"session_id": f"s{index}", "text": text})
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "masked"
        assert payload["final_classifier"]["verdict"] == "PASS"
        assert payload["masked_entities"]
        assert "@" not in payload["sanitized_text"]


def test_sanitize_rejects_empty_text():
    response = client.post("/sanitize", json={"session_id": "s", "text": "   "})

    assert response.status_code == 400

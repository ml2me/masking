from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_uses_only_sanitized_prompt_in_mock_response():
    text = "John asked to email user@example.test"

    response = client.post("/chat", json={"session_id": "chat1", "text": text})

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert "user@example.test" not in payload["sanitized_prompt"]
    assert "user@example.test" in payload["restored_response"]
    assert "<EMAIL_" not in payload["restored_response"]

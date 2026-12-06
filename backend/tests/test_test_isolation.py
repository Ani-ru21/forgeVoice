"""Regression tests for isolation from backend/.env provider settings."""

from fastapi.testclient import TestClient


def test_developer_real_service_flag_cannot_activate_test_providers(
    developer_real_env_client: TestClient,
) -> None:
    response = developer_real_env_client.get("/health")

    assert response.status_code == 200
    assert all(item["mode"] == "mock" for item in response.json()["subsystems"])


def test_isolated_chat_uses_deterministic_gemini_stub(
    developer_real_env_client: TestClient,
) -> None:
    response = developer_real_env_client.post(
        "/api/v1/chat/messages",
        json={"content": "What is the thermal cutoff?"},
    )

    assert response.status_code == 200
    assert response.json()["is_mock"] is True

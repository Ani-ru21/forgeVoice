"""Tests for root and versioned health endpoints."""

from fastapi.testclient import TestClient


def test_root_health_returns_ok_and_mock_subsystems(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers

    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "ForgeVoice"
    assert payload["version"] == "0.1.0"

    subsystems = {item["name"]: item for item in payload["subsystems"]}
    assert set(subsystems.keys()) == {
        "gemini_live",
        "knowledge_retrieval",
        "github_issues",
    }
    assert all(sub["mode"] == "mock" for sub in subsystems.values())


def test_v1_health_matches_root_health_contract(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert len(payload["subsystems"]) == 3

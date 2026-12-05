"""Tests for /api/v1 chat, knowledge, and human-approved action endpoints."""

from fastapi.testclient import TestClient


def test_knowledge_sources_and_conflict_search(client: TestClient) -> None:
    sources_resp = client.get("/api/v1/knowledge/sources")
    assert sources_resp.status_code == 200
    sources = sources_resp.json()
    assert len(sources) >= 3
    assert any(src["status"] == "superseded" for src in sources)

    search_resp = client.post(
        "/api/v1/knowledge/search",
        json={
            "query": "Rev-C thermal cutoff and 24V power rail sequencing",
            "top_k": 5,
            "include_deprecated": True,
        },
    )
    assert search_resp.status_code == 200
    data = search_resp.json()
    assert data["is_mock"] is True
    assert len(data["citations"]) == 2
    assert len(data["conflicts"]) == 1
    assert data["conflicts"][0]["recommended_source_id"] == "SRC-RB-204"


def test_chat_messages_returns_mock_reply_with_citations(client: TestClient) -> None:
    response = client.post(
        "/api/v1/chat/messages",
        json={
            "session_id": "lab-bench-1",
            "content": "HIL rig thermal limit enu ide Rev-C board ge?",
            "language_hint": "en-kn",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_mock"] is True
    assert data["session_id"] == "lab-bench-1"
    assert data["message"]["role"] == "assistant"
    assert data["message"]["language_hint"] == "en-kn"
    assert len(data["message"]["citations"]) >= 1
    assert len(data["proposed_actions"]) >= 1


def test_action_requires_explicit_approval_and_prevents_double_decision(
    client: TestClient,
) -> None:
    list_resp = client.get("/api/v1/actions/proposals")
    assert list_resp.status_code == 200
    proposals = list_resp.json()
    assert len(proposals) >= 2
    assert all(item["status"] == "pending_approval" for item in proposals)
    assert all(item["requires_human_approval"] is True for item in proposals)

    approve_resp = client.post(
        "/api/v1/actions/ACT-101/approve",
        json={"reviewer": "anirudh", "note": "Verified against Rev-C runbook"},
    )
    assert approve_resp.status_code == 200
    approve_data = approve_resp.json()
    assert approve_data["action"]["status"] == "approved"
    assert approve_data["action"]["reviewed_by"] == "anirudh"
    assert approve_data["executed"] is False  # Stubbed in foundation mode

    # Re-approving an already reviewed action must fail with 409 Conflict
    second_resp = client.post(
        "/api/v1/actions/ACT-101/approve",
        json={"reviewer": "anirudh"},
    )
    assert second_resp.status_code == 409
    assert second_resp.json()["error"]["code"] == "invalid_action_state"


def test_action_rejection_and_error_handling(client: TestClient) -> None:
    reject_resp = client.post(
        "/api/v1/actions/ACT-102/reject",
        json={"reviewer": "anirudh", "note": "Will handle in weekly firmware sync"},
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["action"]["status"] == "rejected"
    assert reject_resp.json()["executed"] is False

    missing_resp = client.post(
        "/api/v1/actions/ACT-999/approve",
        json={"reviewer": "anirudh"},
    )
    assert missing_resp.status_code == 404
    assert missing_resp.json()["error"]["code"] == "resource_not_found"

    invalid_resp = client.post(
        "/api/v1/actions/ACT-101/approve",
        json={"reviewer": ""},
    )
    assert invalid_resp.status_code == 422
    assert invalid_resp.json()["error"]["code"] == "validation_error"

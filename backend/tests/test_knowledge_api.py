"""API tests for document ingestion and grounded knowledge queries."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.api.dependencies import get_gemini_live_service, get_knowledge_service
from app.main import create_app
from app.services.gemini_live import GeminiTextService, StubGeminiLiveService
from app.services.knowledge_retrieval import LocalVectorKnowledgeService
from tests.test_knowledge_pipeline import FakeEmbeddingProvider


def make_client(*, real_service_without_key: bool = False) -> TestClient:
    app = create_app()
    knowledge = LocalVectorKnowledgeService(embedding_provider=FakeEmbeddingProvider())
    app.dependency_overrides[get_knowledge_service] = lambda: knowledge
    if real_service_without_key:
        app.dependency_overrides[get_gemini_live_service] = lambda: GeminiTextService(
            api_key=None, model_name="test-model"
        )
    else:
        app.dependency_overrides[get_gemini_live_service] = lambda: StubGeminiLiveService(
            model_name="test-model"
        )
    return TestClient(app)


def test_document_ingestion_and_query_api_return_traceable_evidence() -> None:
    with make_client() as client:
        ingest = client.post(
            "/api/v1/knowledge/documents",
            json={
                "source_id": "SRC-API-001",
                "title": "API Test Runbook",
                "content": "# Fixture\n\nFixture calibration threshold is 70C.",
                "source_type": "runbook",
                "format": "markdown",
                "version": "v1",
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "author": "Test Engineer",
                "status": "active",
            },
        )
        assert ingest.status_code == 200
        assert ingest.json()["chunks_created"] == 1
        assert ingest.json()["embedding_dimension"] == 3

        query = client.post(
            "/api/v1/knowledge/query",
            json={"query": "What is the fixture calibration threshold?", "top_k": 3},
        )
        assert query.status_code == 200
        data = query.json()
        assert data["answer_mode"] == "demo"
        assert data["is_mock"] is True
        assert any(item["source_id"] == "SRC-API-001" for item in data["citations"])
        assert data["context"]


def test_malformed_document_is_rejected_without_indexing() -> None:
    with make_client() as client:
        response = client.post(
            "/api/v1/knowledge/documents",
            json={
                "source_id": "SRC-API-BAD",
                "title": "Malformed",
                "content": "   ",
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "document_ingestion_error"


def test_query_falls_back_to_demo_without_gemini_api_key() -> None:
    with make_client(real_service_without_key=True) as client:
        response = client.post(
            "/api/v1/knowledge/query",
            json={"query": "What is the thermal cutoff?", "top_k": 3},
        )

    assert response.status_code == 200
    assert response.json()["answer_mode"] == "demo"
    assert response.json()["is_mock"] is True

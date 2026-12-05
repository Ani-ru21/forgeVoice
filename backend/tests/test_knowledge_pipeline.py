"""Tests for local ingestion, embeddings, retrieval, citations, and conflicts."""

import asyncio
from datetime import datetime, timezone

import pytest

from app.models.knowledge import DocumentIngestRequest, SourceType
from app.services.knowledge_retrieval import (
    EmbeddingProvider,
    LocalVectorKnowledgeService,
    chunk_document,
)


class FakeEmbeddingProvider(EmbeddingProvider):
    """Small deterministic vector provider for testing store/ranking behavior."""

    @property
    def model_name(self) -> str:
        return "test-semantic-embedding"

    @property
    def dimension(self) -> int:
        return 3

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            lowered = text.lower()
            if any(term in lowered for term in ("thermal", "temperature", "cutoff")):
                vectors.append([1.0, 0.0, 0.0])
            elif any(term in lowered for term in ("can", "crc", "termination")):
                vectors.append([0.0, 1.0, 0.0])
            else:
                vectors.append([0.0, 0.0, 1.0])
        return vectors


def test_markdown_chunking_preserves_heading_and_overlap() -> None:
    chunks = chunk_document(
        "# Thermal\n\n" + "word " * 30,
        document_format="markdown",
        chunk_size=50,
        chunk_overlap=10,
    )

    assert len(chunks) > 1
    assert all(section == "Thermal" for section, _ in chunks)
    assert chunks[0][1].split()[-2:] == chunks[1][1].split()[:2]


def test_local_vector_pipeline_ingests_and_retrieves_traceable_citations() -> None:
    service = LocalVectorKnowledgeService(
        embedding_provider=FakeEmbeddingProvider(),
        chunk_size=300,
        chunk_overlap=30,
    )
    document = DocumentIngestRequest(
        source_id="SRC-TEST-001",
        title="Thermal Test Note",
        source_type=SourceType.LAB_NOTE,
        version="v1",
        updated_at=datetime.now(timezone.utc),
        author="Test Engineer",
        content="# Fixture Calibration\n\nFixture calibration threshold is 70C for this test.",
    )

    chunks_created = asyncio.run(service.ingest_document(document))
    context, citations, sources, conflicts = asyncio.run(
        service.retrieve_context("What is the fixture calibration threshold?", top_k=3)
    )

    assert chunks_created == 1
    assert any(item.source_id == "SRC-TEST-001" for item in context)
    assert any(item.source_id == "SRC-TEST-001" for item in citations)
    assert any(item.version == "v1" for item in citations)
    assert any(item.title == "Thermal Test Note" for item in sources)
    assert conflicts == []
    assert context[0].semantic_score > 0.9


def test_conflict_detection_uses_explicit_supersession_not_just_newest_timestamp() -> None:
    service = LocalVectorKnowledgeService(embedding_provider=FakeEmbeddingProvider())

    _, citations, _, conflicts = asyncio.run(
        service.retrieve_context(
            "thermal cutoff for Rev-C FPGA and 24V rail",
            top_k=5,
            include_deprecated=True,
        )
    )

    assert {citation.source_id for citation in citations} >= {"SRC-RB-204", "SRC-WK-109"}
    assert conflicts
    assert conflicts[0].recommended_source_id == "SRC-RB-204"
    assert "review" not in conflicts[0].summary.lower()


def test_empty_retrieval_returns_no_context() -> None:
    service = LocalVectorKnowledgeService(embedding_provider=FakeEmbeddingProvider())

    context, citations, sources, conflicts = asyncio.run(
        service.retrieve_context("quantum spacecraft telemetry", top_k=5)
    )

    assert context == []
    assert citations == []
    assert sources == []
    assert conflicts == []


def test_empty_document_is_rejected() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        chunk_document("   ", document_format="plain_text")

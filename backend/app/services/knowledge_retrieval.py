"""Knowledge ingestion, local semantic retrieval, citations, and conflicts."""

from abc import ABC, abstractmethod
import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import math
import re
from typing import Sequence

from app.models.knowledge import (
    Citation,
    ConflictNotice,
    DocumentIngestRequest,
    KnowledgeSource,
    RetrievedChunk,
    SourceType,
)


class EmbeddingProvider(ABC):
    """Pluggable interface for converting text into numeric vectors."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the embedding model identifier."""

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the vector dimension."""

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one embedding vector per input text."""


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Local pretrained sentence embedding provider.

    The model is loaded lazily so importing the API does not download weights.
    ``all-MiniLM-L6-v2`` is a genuine semantic embedding model and does not
    require Gemini billing or a remote inference API after its first download.
    """

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        self._model_name = model_name
        self._model = None
        self._dimension: int | None = None

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        self._load_model()
        assert self._dimension is not None
        return self._dimension

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load_model()
        encoded = model.encode(
            list(texts),
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [[float(value) for value in row] for row in encoded.tolist()]

    def _load_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name)
            get_dimension = getattr(
                self._model,
                "get_embedding_dimension",
                self._model.get_sentence_embedding_dimension,
            )
            self._dimension = int(get_dimension())
        return self._model


@dataclass(frozen=True)
class DocumentRecord:
    source: KnowledgeSource
    content: str
    format: str


@dataclass(frozen=True)
class ChunkRecord:
    chunk_id: str
    source: KnowledgeSource
    section: str
    text: str
    embedding: tuple[float, ...]


class KnowledgeRetrievalService(ABC):
    """Contract for knowledge search, ingestion, and health reporting."""

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """Whether this service is only a deterministic mock."""

    @abstractmethod
    async def list_sources(self) -> list[KnowledgeSource]:
        """Return indexed engineering knowledge sources."""

    @abstractmethod
    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[Citation], list[ConflictNotice]]:
        """Retrieve grounded citations and detected source conflicts."""

    @abstractmethod
    async def ingest_document(self, document: DocumentIngestRequest) -> int:
        """Parse, chunk, embed, and index one document."""

    @abstractmethod
    async def retrieve_context(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[RetrievedChunk], list[Citation], list[KnowledgeSource], list[ConflictNotice]]:
        """Return ranked context with traceable metadata and conflicts."""

    @abstractmethod
    async def health_check(self) -> tuple[bool, str]:
        """Return readiness status for the knowledge store."""


_SYNTHETIC_SOURCES: list[KnowledgeSource] = [
    KnowledgeSource(
        source_id="SRC-RB-204",
        title="HIL Test Rig Thermal Shutdown Runbook",
        source_type=SourceType.RUNBOOK,
        version="v2.4",
        updated_at=datetime(2026, 11, 12, 9, 30, tzinfo=timezone.utc),
        author="Platform Reliability Team",
        status="active",
        summary="Updated thermal cutoff threshold to 78C for Rev-C FPGA boards and requires a 150ms 24V rail delay.",
    ),
    KnowledgeSource(
        source_id="SRC-WK-109",
        title="Lab Bench Power & Thermal Limits (Legacy Wiki)",
        source_type=SourceType.WIKI,
        version="v1.1",
        updated_at=datetime(2025, 4, 18, 14, 15, tzinfo=timezone.utc),
        author="Hardware Lab Ops",
        status="superseded",
        superseded_by="SRC-RB-204",
        summary="Legacy bench guide listing an 85C thermal cutoff and immediate 24V power-on for Rev-A/B fixtures.",
    ),
    KnowledgeSource(
        source_id="SRC-GH-412",
        title="GitHub Issue #412: Intermittent CAN bus CRC errors under load",
        source_type=SourceType.GITHUB_ISSUE,
        version="open",
        updated_at=datetime(2026, 11, 28, 16, 45, tzinfo=timezone.utc),
        author="Firmware Team",
        status="active",
        summary="Tracks CRC drops at 1 Mbps when termination jumper J4 is open on Rack B.",
    ),
]

SYNTHETIC_DOCUMENTS: list[DocumentIngestRequest] = [
    DocumentIngestRequest(
        source_id="SRC-RB-204",
        title="HIL Test Rig Thermal Shutdown Runbook",
        source_type=SourceType.RUNBOOK,
        version="v2.4",
        updated_at=datetime(2026, 11, 12, 9, 30, tzinfo=timezone.utc),
        author="Platform Reliability Team",
        status="active",
        summary=_SYNTHETIC_SOURCES[0].summary,
        content=(
            "# Rev-C Thermal Cutoff\n\n"
            "For Rev-C FPGA assemblies, set the thermal warning at 72C and the hard "
            "thermal cutoff at 78C. Enforce a 150ms 24V rail sequencing delay before "
            "starting the HIL test. This runbook is the active procedure for Rev-C hardware."
        ),
    ),
    DocumentIngestRequest(
        source_id="SRC-WK-109",
        title="Lab Bench Power & Thermal Limits (Legacy Wiki)",
        source_type=SourceType.WIKI,
        version="v1.1",
        updated_at=datetime(2025, 4, 18, 14, 15, tzinfo=timezone.utc),
        author="Hardware Lab Ops",
        status="superseded",
        superseded_by="SRC-RB-204",
        summary=_SYNTHETIC_SOURCES[1].summary,
        content=(
            "# Legacy Thermal Thresholds\n\n"
            "The legacy wiki configures a hard thermal shutdown at 85C and allows "
            "immediate 24V power-on for older Rev-A/B fixtures. It is superseded for Rev-C."
        ),
    ),
    DocumentIngestRequest(
        source_id="SRC-GH-412",
        title="GitHub Issue #412: Intermittent CAN bus CRC errors under load",
        source_type=SourceType.GITHUB_ISSUE,
        version="open",
        updated_at=datetime(2026, 11, 28, 16, 45, tzinfo=timezone.utc),
        author="Firmware Team",
        status="active",
        summary=_SYNTHETIC_SOURCES[2].summary,
        format="plain_text",
        content=(
            "Bench reproduction notes: Rack B shows intermittent CAN CRC drops at 1 Mbps "
            "above 80% bus load when jumper J4 120-ohm termination is open. Verify J4 "
            "continuity before replacing the transceiver."
        ),
    ),
]


def chunk_document(
    content: str,
    *,
    document_format: str,
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> list[tuple[str, str]]:
    """Split Markdown/plain text into section-aware, overlapping chunks."""
    if not content.strip():
        raise ValueError("Document content must not be empty.")
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size.")

    sections: list[tuple[str, str]] = []
    current_heading = "Document"
    current_lines: list[str] = []

    def flush() -> None:
        text = " ".join(line.strip() for line in current_lines if line.strip())
        if text:
            sections.append((current_heading, text))

    for line in content.splitlines():
        stripped = line.strip()
        if document_format == "markdown" and stripped.startswith("#"):
            flush()
            current_lines.clear()
            current_heading = stripped.lstrip("#").strip() or "Document"
        elif stripped:
            current_lines.append(stripped)
        elif current_lines:
            flush()
            current_lines.clear()
    flush()

    chunks: list[tuple[str, str]] = []
    for section, text in sections:
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk = text[start:end].strip()
            if chunk:
                chunks.append((section, chunk))
            if end >= len(text):
                break
            start = end - chunk_overlap
    if not chunks:
        raise ValueError("Document did not contain indexable text.")
    return chunks


class LocalVectorKnowledgeService(KnowledgeRetrievalService):
    """In-memory vector store backed by local sentence-transformer embeddings."""

    def __init__(
        self,
        *,
        embedding_provider: EmbeddingProvider | None = None,
        chunk_size: int = 800,
        chunk_overlap: int = 120,
        min_relevance: float = 0.52,
    ) -> None:
        self._embedding_provider = embedding_provider or SentenceTransformerEmbeddingProvider()
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._min_relevance = min_relevance
        self._documents: dict[str, DocumentRecord] = {}
        self._chunks: list[ChunkRecord] = []
        self._seeded = False
        self._seed_lock = asyncio.Lock()

    @property
    def is_mock(self) -> bool:
        return False

    @property
    def embedding_provider(self) -> EmbeddingProvider:
        return self._embedding_provider

    async def list_sources(self) -> list[KnowledgeSource]:
        await self._ensure_seeded()
        return [record.source for record in self._documents.values()]

    async def ingest_document(self, document: DocumentIngestRequest) -> int:
        await self._ensure_seeded()
        return await asyncio.to_thread(self._ingest_sync, document)

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[Citation], list[ConflictNotice]]:
        _, citations, _, conflicts = await self.retrieve_context(
            query, top_k=top_k, include_deprecated=include_deprecated
        )
        return citations, conflicts

    async def retrieve_context(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[RetrievedChunk], list[Citation], list[KnowledgeSource], list[ConflictNotice]]:
        await self._ensure_seeded()
        if not query.strip():
            return [], [], [], []
        ranked = await asyncio.to_thread(self._rank_sync, query)
        candidate_ranked = [item for item in ranked if item[3] >= self._min_relevance]
        conflicts = self._detect_conflicts(candidate_ranked[: max(top_k * 2, 6)])
        visible = [
            item
            for item in candidate_ranked
            if include_deprecated or item[0].source.status == "active"
        ][:top_k]
        context = [self._to_context(item) for item in visible]
        citations = [self._to_citation(item) for item in visible]
        source_ids = {item[0].source.source_id for item in visible}
        sources = [
            record.source
            for record in self._documents.values()
            if record.source.source_id in source_ids
        ]
        return context, citations, sources, conflicts

    async def health_check(self) -> tuple[bool, str]:
        return True, "Local vector store configured with lazy sentence-transformer indexing."

    async def _ensure_seeded(self) -> None:
        if self._seeded:
            return
        async with self._seed_lock:
            if not self._seeded:
                await asyncio.to_thread(self._seed_sync)
                self._seeded = True

    def _seed_sync(self) -> None:
        for document in SYNTHETIC_DOCUMENTS:
            self._ingest_sync(document)

    def _ingest_sync(self, document: DocumentIngestRequest) -> int:
        source = KnowledgeSource(
            source_id=document.source_id,
            title=document.title,
            source_type=document.source_type,
            version=document.version,
            updated_at=document.updated_at,
            author=document.author,
            url=document.url,
            status=document.status,
            superseded_by=document.superseded_by,
            summary=document.summary or document.content[:240],
        )
        chunks = chunk_document(
            document.content,
            document_format=document.format,
            chunk_size=self._chunk_size,
            chunk_overlap=self._chunk_overlap,
        )
        embeddings = self._embedding_provider.embed([text for _, text in chunks])
        if len(embeddings) != len(chunks):
            raise ValueError("Embedding provider returned an unexpected number of vectors.")
        self._documents[document.source_id] = DocumentRecord(
            source=source, content=document.content, format=document.format
        )
        self._chunks = [
            chunk for chunk in self._chunks if chunk.source.source_id != document.source_id
        ]
        self._chunks.extend(
            ChunkRecord(
                chunk_id=self._chunk_id(document.source_id, index, text),
                source=source,
                section=section,
                text=text,
                embedding=tuple(embedding),
            )
            for index, ((section, text), embedding) in enumerate(zip(chunks, embeddings))
        )
        return len(chunks)

    def _rank_sync(self, query: str) -> list[tuple[ChunkRecord, float, float, float]]:
        query_embedding = self._embedding_provider.embed([query])[0]
        query_tokens = _tokens(query)
        scored: list[tuple[ChunkRecord, float, float, float]] = []
        for chunk in self._chunks:
            semantic = max(
                0.0,
                min(1.0, (self._cosine(query_embedding, chunk.embedding) + 1.0) / 2.0),
            )
            keyword = len(query_tokens & _tokens(chunk.text)) / max(len(query_tokens), 1)
            relevance = 0.8 * semantic + 0.2 * keyword
            scored.append((chunk, semantic, keyword, relevance))
        return sorted(scored, key=lambda item: item[3], reverse=True)

    def _to_context(self, item: tuple[ChunkRecord, float, float, float]) -> RetrievedChunk:
        chunk, semantic, keyword, relevance = item
        return RetrievedChunk(
            chunk_id=chunk.chunk_id,
            source_id=chunk.source.source_id,
            section=chunk.section,
            text=chunk.text,
            semantic_score=semantic,
            keyword_score=keyword,
            relevance_score=relevance,
        )

    def _to_citation(self, item: tuple[ChunkRecord, float, float, float]) -> Citation:
        chunk, _, _, relevance = item
        citation_key = hashlib.sha1(chunk.chunk_id.encode("utf-8")).hexdigest()[:10]
        return Citation(
            citation_id=f"CIT-{citation_key}",
            source_id=chunk.source.source_id,
            title=chunk.source.title,
            source_type=chunk.source.source_type,
            version=chunk.source.version,
            section=chunk.section,
            excerpt=chunk.text[:600],
            relevance_score=relevance,
            updated_at=chunk.source.updated_at,
            is_outdated=chunk.source.status != "active",
        )

    def _detect_conflicts(
        self, ranked: list[tuple[ChunkRecord, float, float, float]]
    ) -> list[ConflictNotice]:
        conflicts: list[ConflictNotice] = []
        seen: set[tuple[str, str]] = set()
        for left_index, left_item in enumerate(ranked):
            left = left_item[0]
            for right_item in ranked[left_index + 1 :]:
                right = right_item[0]
                if left.source.source_id == right.source.source_id:
                    continue
                pair = tuple(sorted((left.source.source_id, right.source.source_id)))
                if pair in seen or len(_meaningful_tokens(left.text) & _meaningful_tokens(right.text)) < 2:
                    continue
                left_numbers = set(re.findall(r"\d+(?:\.\d+)?", left.text))
                right_numbers = set(re.findall(r"\d+(?:\.\d+)?", right.text))
                if not left_numbers or not right_numbers or left_numbers == right_numbers:
                    continue
                seen.add(pair)
                recommended = None
                if left.source.superseded_by == right.source.source_id:
                    recommended = right.source.source_id
                elif right.source.superseded_by == left.source.source_id:
                    recommended = left.source.source_id
                recommendation = (
                    f" Explicit supersession points to {recommended}."
                    if recommended
                    else " No source was automatically preferred; review both versions."
                )
                conflicts.append(
                    ConflictNotice(
                        conflict_id=f"CONF-{hashlib.sha1('|'.join(pair).encode()).hexdigest()[:10]}",
                        topic=f"Potential disagreement between {pair[0]} and {pair[1]}",
                        summary=(
                            f"Evidence differs: {left.source.source_id} says '{left.text[:180]}', "
                            f"while {right.source.source_id} says '{right.text[:180]}'.{recommendation}"
                        ),
                        conflicting_source_ids=list(pair),
                        recommended_source_id=recommended,
                        severity="warning",
                    )
                )
        return conflicts

    @staticmethod
    def _chunk_id(source_id: str, index: int, text: str) -> str:
        digest = hashlib.sha1(f"{source_id}:{index}:{text}".encode("utf-8")).hexdigest()[:12]
        return f"{source_id}-chunk-{digest}"

    @staticmethod
    def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
        denominator = math.sqrt(sum(value * value for value in left)) * math.sqrt(
            sum(value * value for value in right)
        )
        if denominator == 0:
            return 0.0
        return sum(a * b for a, b in zip(left, right)) / denominator


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


_CONFLICT_STOPWORDS = {
    "a", "above", "active", "allows", "and", "at", "before", "for", "from",
    "in", "is", "it", "of", "on", "older", "the", "this", "to", "when", "with",
}


def _meaningful_tokens(text: str) -> set[str]:
    return {
        token
        for token in _tokens(text)
        if token not in _CONFLICT_STOPWORDS and len(token) > 2
    }


class StubKnowledgeRetrievalService(KnowledgeRetrievalService):
    """Deterministic Phase 1 stub retained for tests and offline UI fixtures."""

    @property
    def is_mock(self) -> bool:
        return True

    async def list_sources(self) -> list[KnowledgeSource]:
        return list(_SYNTHETIC_SOURCES)

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[Citation], list[ConflictNotice]]:
        normalized = query.lower()
        citations: list[Citation] = []
        conflicts: list[ConflictNotice] = []
        if any(term in normalized for term in ("thermal", "temp", "24v", "fpga", "power", "hil")):
            citations.append(
                Citation(
                    citation_id="CIT-001",
                    source_id="SRC-RB-204",
                    title="HIL Test Rig Thermal Shutdown Runbook",
                    source_type=SourceType.RUNBOOK,
                    version="v2.4",
                    section="Section 3.2 - Rev-C Thermal Cutoff",
                    excerpt="Set warning at 72C and hard shutdown at 78C for Rev-C FPGA assemblies; enforce 150ms 24V sequencing delay.",
                    relevance_score=0.94,
                    updated_at=_SYNTHETIC_SOURCES[0].updated_at,
                )
            )
            if include_deprecated:
                citations.append(
                    Citation(
                        citation_id="CIT-002",
                        source_id="SRC-WK-109",
                        title="Lab Bench Power & Thermal Limits (Legacy Wiki)",
                        source_type=SourceType.WIKI,
                        version="v1.1",
                        section="Thermal Thresholds",
                        excerpt="Hard thermal shutdown configured at 85C; no 24V delay required.",
                        relevance_score=0.71,
                        updated_at=_SYNTHETIC_SOURCES[1].updated_at,
                        is_outdated=True,
                    )
                )
            conflicts.append(
                ConflictNotice(
                    conflict_id="CONF-001",
                    topic="Rev-C Thermal Cutoff & 24V Sequencing",
                    summary="Legacy Wiki v1.1 specifies 85C with no 24V delay, conflicting with active Runbook v2.4 requiring 78C and a 150ms delay.",
                    conflicting_source_ids=["SRC-RB-204", "SRC-WK-109"],
                    recommended_source_id="SRC-RB-204",
                    severity="warning",
                )
            )
        else:
            citations.append(
                Citation(
                    citation_id="CIT-003",
                    source_id="SRC-GH-412",
                    title="GitHub Issue #412: Intermittent CAN bus CRC errors under load",
                    source_type=SourceType.GITHUB_ISSUE,
                    version="open",
                    section="Bench Reproduction Notes",
                    excerpt="Verify jumper J4 120-ohm termination on Rack B harness when observing CRC drops above 80% bus load.",
                    relevance_score=0.82,
                    updated_at=_SYNTHETIC_SOURCES[2].updated_at,
                )
            )
        return citations[:top_k], conflicts

    async def ingest_document(self, document: DocumentIngestRequest) -> int:
        raise RuntimeError("The stub knowledge service does not support ingestion.")

    async def retrieve_context(
        self,
        query: str,
        *,
        top_k: int = 5,
        include_deprecated: bool = False,
    ) -> tuple[list[RetrievedChunk], list[Citation], list[KnowledgeSource], list[ConflictNotice]]:
        citations, conflicts = await self.search(
            query, top_k=top_k, include_deprecated=include_deprecated
        )
        context = [
            RetrievedChunk(
                chunk_id=citation.citation_id,
                source_id=citation.source_id,
                section=citation.section,
                text=citation.excerpt,
                semantic_score=citation.relevance_score,
                keyword_score=citation.relevance_score,
                relevance_score=citation.relevance_score,
            )
            for citation in citations
        ]
        citation_source_ids = {citation.source_id for citation in citations}
        sources = [
            source for source in _SYNTHETIC_SOURCES if source.source_id in citation_source_ids
        ]
        return context, citations, sources, conflicts

    async def health_check(self) -> tuple[bool, str]:
        return False, "Knowledge retrieval is using synthetic in-memory stub data."

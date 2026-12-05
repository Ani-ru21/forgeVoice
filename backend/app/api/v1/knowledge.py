"""Knowledge ingestion, retrieval, and grounded query endpoints."""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_knowledge_service
from app.core.exceptions import DocumentIngestionError, GeminiServiceError
from app.models.knowledge import (
    DocumentIngestRequest,
    DocumentIngestResponse,
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSource,
)
from app.services.gemini_live import GeminiLiveService
from app.api.dependencies import get_gemini_live_service
from app.services.knowledge_retrieval import KnowledgeRetrievalService

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get(
    "/sources",
    response_model=list[KnowledgeSource],
    summary="List indexed engineering knowledge sources",
)
async def list_knowledge_sources(
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
) -> list[KnowledgeSource]:
    """Return metadata for indexed knowledge sources."""
    return await knowledge.list_sources()


@router.post(
    "/search",
    response_model=KnowledgeSearchResponse,
    summary="Search local semantic engineering knowledge",
)
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
) -> KnowledgeSearchResponse:
    """Search indexed documents and return citations plus conflict notices."""
    citations, conflicts = await knowledge.search(
        payload.query,
        top_k=payload.top_k,
        include_deprecated=payload.include_deprecated,
    )
    return KnowledgeSearchResponse(
        query=payload.query,
        is_mock=knowledge.is_mock,
        citations=citations,
        conflicts=conflicts,
    )


@router.post(
    "/documents",
    response_model=DocumentIngestResponse,
    summary="Ingest one Markdown or plain-text document",
)
async def ingest_knowledge_document(
    payload: DocumentIngestRequest,
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
) -> DocumentIngestResponse:
    """Parse, chunk, embed, and index one versioned document."""
    try:
        chunks_created = await knowledge.ingest_document(payload)
    except (ValueError, RuntimeError) as exc:
        raise DocumentIngestionError(str(exc)) from exc
    source = (await knowledge.list_sources())
    indexed_source = next(item for item in source if item.source_id == payload.source_id)
    embedding_provider = getattr(knowledge, "embedding_provider", None)
    return DocumentIngestResponse(
        source=indexed_source,
        chunks_created=chunks_created,
        embedding_model=(
            embedding_provider.model_name if embedding_provider else "stub"
        ),
        embedding_dimension=(embedding_provider.dimension if embedding_provider else 0),
        is_mock=knowledge.is_mock,
    )


@router.post(
    "/query",
    response_model=KnowledgeQueryResponse,
    summary="Retrieve evidence and synthesize a grounded answer",
)
async def query_knowledge(
    payload: KnowledgeQueryRequest,
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
    gemini: GeminiLiveService = Depends(get_gemini_live_service),
) -> KnowledgeQueryResponse:
    """Retrieve local evidence, detect conflicts, and optionally ask Gemini."""
    context, citations, sources, conflicts = await knowledge.retrieve_context(
        payload.query,
        top_k=payload.top_k,
        include_deprecated=payload.include_deprecated,
    )
    answer_mode = "demo"
    answer = _demo_answer(payload.query, citations, conflicts)
    if context and not gemini.is_mock:
        grounded_prompt = _grounded_prompt(payload.query, context, conflicts)
        try:
            answer = await gemini.generate_reply(
                session_id="knowledge-query",
                prompt=grounded_prompt,
                language_hint=payload.language_hint,
            )
            answer_mode = "gemini"
        except GeminiServiceError:
            # Retrieval remains useful when Gemini is unavailable or billing is off.
            answer_mode = "demo"
    return KnowledgeQueryResponse(
        query=payload.query,
        answer=answer,
        answer_mode=answer_mode,
        is_mock=answer_mode == "demo",
        context=context,
        citations=citations,
        sources=sources,
        conflicts=conflicts,
    )


def _grounded_prompt(query: str, context: list, conflicts: list) -> str:
    evidence = "\n".join(
        f"[{item.source_id} | {item.section}] {item.text}" for item in context
    )
    conflict_text = "\n".join(f"- {conflict.summary}" for conflict in conflicts)
    return (
        "Answer the engineering question using only the retrieved evidence below. "
        "Distinguish direct evidence from inference. Mention uncertainty and conflicts. "
        "Do not invent facts or citations.\n\n"
        f"Question: {query}\n\nEvidence:\n{evidence}\n\n"
        f"Potential conflicts:\n{conflict_text or 'None detected.'}"
    )


def _demo_answer(query: str, citations: list, conflicts: list) -> str:
    if not citations:
        return (
            "[Demo mode] No indexed evidence matched this question. "
            "I cannot provide a grounded engineering answer yet."
        )
    source_list = ", ".join(f"{item.source_id} ({item.version})" for item in citations)
    conflict_note = (
        " Potential conflicting evidence was detected; review the cited sources."
        if conflicts
        else ""
    )
    return (
        f"[Demo mode] Retrieved evidence for '{query}' from {source_list}. "
        "The local pipeline returned the cited context, but Gemini answer synthesis "
        f"is unavailable.{conflict_note}"
    )

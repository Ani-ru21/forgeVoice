"""Stubbed knowledge source and search endpoints under /api/v1/knowledge."""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_knowledge_service
from app.models.knowledge import (
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSource,
)
from app.services.knowledge_retrieval import KnowledgeRetrievalService

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get(
    "/sources",
    response_model=list[KnowledgeSource],
    summary="List synthetic engineering knowledge sources",
)
async def list_knowledge_sources(
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
) -> list[KnowledgeSource]:
    """Return metadata for indexed knowledge sources."""
    return await knowledge.list_sources()


@router.post(
    "/search",
    response_model=KnowledgeSearchResponse,
    summary="Search synthetic engineering knowledge",
)
async def search_knowledge(
    payload: KnowledgeSearchRequest,
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
) -> KnowledgeSearchResponse:
    """Search synthetic documents and return citations plus conflict notices."""
    citations, conflicts = await knowledge.search(
        payload.query,
        top_k=payload.top_k,
        include_deprecated=payload.include_deprecated,
    )
    return KnowledgeSearchResponse(
        query=payload.query,
        is_mock=True,
        citations=citations,
        conflicts=conflicts,
    )

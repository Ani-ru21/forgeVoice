"""Health endpoints for ForgeVoice."""

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    get_gemini_live_service,
    get_github_client,
    get_knowledge_service,
)
from app.core.config import Settings, get_settings
from app.integrations.github_issues import GitHubIssuesClient
from app.models.health import HealthResponse, SubsystemHealth
from app.services.gemini_live import GeminiLiveService
from app.services.knowledge_retrieval import KnowledgeRetrievalService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check(
    settings: Settings = Depends(get_settings),
    gemini: GeminiLiveService = Depends(get_gemini_live_service),
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
    github: GitHubIssuesClient = Depends(get_github_client),
) -> HealthResponse:
    """Return service liveness and explicit stub/unconfigured status for integrations."""
    gemini_ready, gemini_detail = await gemini.health_check()
    knowledge_ready, knowledge_detail = await knowledge.health_check()
    github_ready, github_detail = await github.health_check()

    def _mode(ready: bool) -> str:
        if ready:
            return "ready"
        return "mock" if settings.use_mock_services else "unconfigured"

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        subsystems=[
            SubsystemHealth(
                name="gemini_live",
                mode=_mode(gemini_ready),  # type: ignore[arg-type]
                detail=gemini_detail,
            ),
            SubsystemHealth(
                name="knowledge_retrieval",
                mode=_mode(knowledge_ready),  # type: ignore[arg-type]
                detail=knowledge_detail,
            ),
            SubsystemHealth(
                name="github_issues",
                mode=_mode(github_ready),  # type: ignore[arg-type]
                detail=github_detail,
            ),
        ],
    )

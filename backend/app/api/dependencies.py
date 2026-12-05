"""FastAPI dependency providers for ForgeVoice services."""

from functools import lru_cache

from app.core.config import get_settings
from app.integrations.github_issues import GitHubIssuesClient, StubGitHubIssuesClient
from app.services.action_approval import ActionApprovalService
from app.services.gemini_live import GeminiLiveService, StubGeminiLiveService
from app.services.knowledge_retrieval import (
    KnowledgeRetrievalService,
    StubKnowledgeRetrievalService,
)


@lru_cache
def get_github_client() -> GitHubIssuesClient:
    """Return the GitHub Issues client (stubbed in foundation)."""
    return StubGitHubIssuesClient()


@lru_cache
def get_gemini_live_service() -> GeminiLiveService:
    """Return the Gemini Live service (stubbed in foundation)."""
    settings = get_settings()
    return StubGeminiLiveService(model_name=settings.gemini_live_model)


@lru_cache
def get_knowledge_service() -> KnowledgeRetrievalService:
    """Return the knowledge retrieval service (synthetic stub in foundation)."""
    return StubKnowledgeRetrievalService()


@lru_cache
def get_action_approval_service() -> ActionApprovalService:
    """Return the human-in-the-loop proposed action service."""
    return ActionApprovalService(github_client=get_github_client())

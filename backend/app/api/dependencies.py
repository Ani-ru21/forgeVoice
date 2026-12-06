"""FastAPI dependency providers for ForgeVoice services."""

from functools import lru_cache

from app.core.config import get_settings
from app.integrations.github_issues import (
    GitHubIssuesApiClient,
    GitHubIssuesClient,
    StubGitHubIssuesClient,
)
from app.services.action_approval import ActionApprovalService
from app.services.gemini_live import (
    GeminiLiveService,
    GeminiTextService,
    StubGeminiLiveService,
)
from app.services.gemini_live_audio import GeminiLiveAudioService, StubGeminiLiveAudioService
from app.services.knowledge_retrieval import (
    KnowledgeRetrievalService,
    LocalVectorKnowledgeService,
    SentenceTransformerEmbeddingProvider,
)


@lru_cache
def get_github_client() -> GitHubIssuesClient:
    """Return the configured GitHub REST client or the offline stub."""
    settings = get_settings()
    if settings.use_mock_services:
        return StubGitHubIssuesClient()
    return GitHubIssuesApiClient(
        token=settings.github_token,
        owner=settings.github_repo_owner,
        repository=settings.github_repo_name,
        timeout_seconds=settings.github_api_timeout_seconds,
    )


@lru_cache
def get_gemini_live_service() -> GeminiLiveService:
    """Return the configured Gemini text service or the offline stub."""
    settings = get_settings()
    if settings.use_mock_services:
        return StubGeminiLiveService(model_name=settings.gemini_text_model)
    return GeminiTextService(
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_text_model,
        timeout_seconds=settings.gemini_timeout_seconds,
    )


@lru_cache
def get_gemini_live_audio_service() -> GeminiLiveAudioService:
    """Return the native audio Live service without changing text Gemini DI."""
    settings = get_settings()
    if settings.use_mock_services:
        return StubGeminiLiveAudioService(model_name=settings.gemini_live_model)
    return GeminiLiveAudioService(
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_live_model,
        timeout_seconds=settings.gemini_live_timeout_seconds,
    )


@lru_cache
def get_knowledge_service() -> KnowledgeRetrievalService:
    """Return the local semantic vector service independent of Gemini billing."""
    settings = get_settings()
    return LocalVectorKnowledgeService(
        embedding_provider=SentenceTransformerEmbeddingProvider(
            settings.knowledge_embedding_model
        ),
        chunk_size=settings.knowledge_chunk_size,
        chunk_overlap=settings.knowledge_chunk_overlap,
    )


@lru_cache
def get_action_approval_service() -> ActionApprovalService:
    """Return the human-in-the-loop proposed action service."""
    settings = get_settings()
    configured_repository = None
    if settings.github_repo_owner and settings.github_repo_name:
        configured_repository = (
            f"{settings.github_repo_owner}/{settings.github_repo_name}"
        )
    return ActionApprovalService(
        github_client=get_github_client(),
        target_repository=configured_repository,
    )

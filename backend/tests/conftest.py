"""Shared pytest fixtures for ForgeVoice backend tests."""

import pytest
from fastapi.testclient import TestClient

import app.api.dependencies as dependency_module
import app.main as main_module
from app.api.dependencies import (
    get_action_approval_service,
    get_gemini_live_audio_service,
    get_gemini_live_service,
    get_github_client,
    get_knowledge_service,
)
from app.core import config as config_module
from app.core.config import Settings
from app.integrations.github_issues import StubGitHubIssuesClient
from app.main import create_app
from app.services.action_approval import ActionApprovalService
from app.services.gemini_live import StubGeminiLiveService
from app.services.gemini_live_audio import StubGeminiLiveAudioService
from app.services.knowledge_retrieval import StubKnowledgeRetrievalService


def _test_settings() -> Settings:
    """Build settings without consulting the developer's .env file."""
    return Settings(
        _env_file=None,
        app_env="test",
        use_mock_services=True,
        gemini_api_key=None,
        gemini_text_model="gemini-test-model",
        gemini_live_model="gemini-test-live-model",
        github_token=None,
        github_repo_owner=None,
        github_repo_name=None,
    )


def _isolated_app(monkeypatch: pytest.MonkeyPatch):
    """Create an app whose provider dependencies are deterministic stubs."""
    settings = _test_settings()

    # create_app() and lifespan read settings directly, so patch those calls
    # in addition to overriding FastAPI's Settings dependency.
    monkeypatch.setattr(main_module, "get_settings", lambda: settings)
    monkeypatch.setattr(dependency_module, "get_settings", lambda: settings)

    app = create_app()
    fresh_action_service = ActionApprovalService(github_client=StubGitHubIssuesClient())
    app.dependency_overrides[config_module.get_settings] = lambda: settings
    app.dependency_overrides[get_action_approval_service] = lambda: fresh_action_service
    app.dependency_overrides[get_knowledge_service] = StubKnowledgeRetrievalService
    app.dependency_overrides[get_gemini_live_service] = lambda: StubGeminiLiveService(
        model_name=settings.gemini_text_model
    )
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: StubGeminiLiveAudioService(
        model_name=settings.gemini_live_model
    )
    app.dependency_overrides[get_github_client] = StubGitHubIssuesClient
    return app


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Provide an isolated TestClient with no external provider access."""
    app = _isolated_app(monkeypatch)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def developer_real_env_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Build the isolated app even when a developer selects real services."""
    monkeypatch.setenv("USE_MOCK_SERVICES", "false")
    app = _isolated_app(monkeypatch)
    with TestClient(app) as test_client:
        yield test_client

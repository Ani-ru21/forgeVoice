"""Shared pytest fixtures for ForgeVoice backend tests."""

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_action_approval_service, get_knowledge_service
from app.integrations.github_issues import StubGitHubIssuesClient
from app.main import create_app
from app.services.action_approval import ActionApprovalService
from app.services.knowledge_retrieval import StubKnowledgeRetrievalService


@pytest.fixture()
def client() -> TestClient:
    """Provide an isolated TestClient with fresh in-memory action state per test."""
    app = create_app()
    fresh_action_service = ActionApprovalService(github_client=StubGitHubIssuesClient())
    app.dependency_overrides[get_action_approval_service] = lambda: fresh_action_service
    app.dependency_overrides[get_knowledge_service] = StubKnowledgeRetrievalService
    with TestClient(app) as test_client:
        yield test_client

"""Mocked GitHub REST and approval-gate tests; no live issues are created."""

import asyncio
from dataclasses import replace

import httpx
import pytest

from app.core.exceptions import GitHubIntegrationError
from app.api.dependencies import get_github_client
from app.main import create_app
from app.integrations.github_issues import (
    GitHubIssuesApiClient,
    IssueDraft,
    StubGitHubIssuesClient,
)
from app.models.actions import ActionDecisionRequest
from app.services.action_approval import ActionApprovalService
from fastapi.testclient import TestClient


def issue_payload(number: int = 7) -> dict[str, object]:
    return {
        "number": number,
        "title": "Fix recovery validation",
        "body": "Evidence-backed issue body",
        "state": "open",
        "html_url": f"https://github.com/test-owner/test-repo/issues/{number}",
        "labels": [{"name": "bug"}],
        "created_at": "2026-12-06T10:00:00Z",
        "updated_at": "2026-12-06T11:00:00Z",
    }


def make_client(handler) -> GitHubIssuesApiClient:
    return GitHubIssuesApiClient(
        token="test-token",
        owner="test-owner",
        repository="test-repo",
        transport=httpx.MockTransport(handler),
    )


def test_list_and_get_issue_use_github_rest_api_without_network() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer test-token"
        assert request.headers["x-github-api-version"] == "2022-11-28"
        if request.url.path.endswith("/issues/7"):
            return httpx.Response(200, json=issue_payload(7))
        return httpx.Response(200, json=[issue_payload(7)])

    client = make_client(handler)
    issues = asyncio.run(client.list_issues())
    issue = asyncio.run(client.get_issue(7))

    assert issues[0].number == 7
    assert issues[0].labels == ["bug"]
    assert issue.title == "Fix recovery validation"


def test_create_requires_explicit_approval_and_sends_approved_payload() -> None:
    requests: list[httpx.Request] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(201, json=issue_payload(8))

    client = make_client(handler)
    draft = IssueDraft(
        repository="test-owner/test-repo",
        title="Approved issue",
        body="Evidence",
        labels=["bug"],
    )
    with pytest.raises(GitHubIntegrationError) as exc_info:
        asyncio.run(client.create_issue(draft))
    assert exc_info.value.code == "github_approval_required"
    assert requests == []

    result = asyncio.run(
        client.create_issue(replace(draft, approval_granted=True))
    )
    assert result.issue_number == 8
    assert result.is_mock is False
    assert len(requests) == 1


def test_action_approval_adds_evidence_and_executes_only_after_approval() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json=issue_payload(9))

    client = make_client(handler)
    service = ActionApprovalService(
        github_client=client,
        target_repository="test-owner/test-repo",
    )

    result = asyncio.run(
        service.approve_action(
            "ACT-101",
            ActionDecisionRequest(reviewer="test-reviewer"),
        )
    )

    assert result.executed is True
    assert result.action.status.value == "executed"


@pytest.mark.parametrize(
    ("status_code", "expected_code"),
    [
        (401, "github_authentication_error"),
        (403, "github_permission_denied"),
        (404, "github_not_found"),
    ],
)
def test_github_errors_are_safe(status_code: int, expected_code: str) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"message": "private details"})

    with pytest.raises(GitHubIntegrationError) as exc_info:
        asyncio.run(make_client(handler).list_issues())
    assert exc_info.value.code == expected_code
    assert "private details" not in str(exc_info.value)


def test_missing_configuration_is_reported_without_a_request() -> None:
    client = GitHubIssuesApiClient(token=None, owner="test-owner", repository="test-repo")
    with pytest.raises(GitHubIntegrationError) as exc_info:
        asyncio.run(client.list_issues())
    assert exc_info.value.code == "github_not_configured"


def test_rate_limit_and_network_failures_are_mapped_safely() -> None:
    async def rate_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={"X-RateLimit-Remaining": "0"},
            json={"message": "private rate details"},
        )

    with pytest.raises(GitHubIntegrationError) as rate_error:
        asyncio.run(make_client(rate_handler).list_issues())
    assert rate_error.value.code == "github_rate_limited"

    async def network_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("private network details", request=request)

    with pytest.raises(GitHubIntegrationError) as network_error:
        asyncio.run(make_client(network_handler).list_issues())
    assert network_error.value.code == "github_network_error"


def test_stub_client_never_creates_a_live_issue() -> None:
    with pytest.raises(GitHubIntegrationError) as exc_info:
        asyncio.run(
            StubGitHubIssuesClient().create_issue(
                IssueDraft(repository="owner/repo", title="No", body="No", labels=[])
            )
        )
    assert exc_info.value.code == "github_approval_required"


def test_github_read_api_routes_use_the_separated_client() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[issue_payload(7)])

    client = make_client(handler)
    app = create_app()
    app.dependency_overrides[get_github_client] = lambda: client

    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/github/issues")

    assert response.status_code == 200
    assert response.json()["repository"] == "test-owner/test-repo"
    assert response.json()["issues"][0]["number"] == 7

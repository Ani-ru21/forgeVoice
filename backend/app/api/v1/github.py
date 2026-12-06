"""Read-only GitHub issue endpoints under /api/v1/github."""

from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_github_client
from app.integrations.github_issues import GitHubIssuesClient
from app.models.github import GitHubIssueListResponse, GitHubIssueResponse


router = APIRouter(prefix="/github", tags=["github"])


@router.get("/issues", response_model=GitHubIssueListResponse)
async def list_github_issues(
    state: Literal["open", "closed", "all"] = Query(default="open"),
    per_page: int = Query(default=30, ge=1, le=100),
    client: GitHubIssuesClient = Depends(get_github_client),
) -> GitHubIssueListResponse:
    """List issues from the configured repository without side effects."""
    issues = await client.list_issues(state=state, per_page=per_page)
    return GitHubIssueListResponse(
        repository=getattr(client, "configured_repository", None) or "mock",
        issues=[GitHubIssueResponse.model_validate(issue.__dict__) for issue in issues],
    )


@router.get("/issues/{issue_number}", response_model=GitHubIssueResponse)
async def get_github_issue(
    issue_number: int,
    client: GitHubIssuesClient = Depends(get_github_client),
) -> GitHubIssueResponse:
    """Retrieve one issue from the configured repository without side effects."""
    issue = await client.get_issue(issue_number)
    return GitHubIssueResponse.model_validate(issue.__dict__)

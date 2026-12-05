"""GitHub Issues integration interface and foundation stub.

No external HTTP calls are performed in the foundation phase.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class IssueDraft:
    """Validated payload representing a human-approved GitHub issue draft."""

    repository: str
    title: str
    body: str
    labels: list[str]


@dataclass(frozen=True)
class CreatedIssueResult:
    """Outcome of submitting a human-approved GitHub issue."""

    issue_number: int | None
    url: str | None
    is_mock: bool
    detail: str


class GitHubIssuesClient(ABC):
    """Abstract interface for creating and reading GitHub issues."""

    @abstractmethod
    async def create_issue(self, draft: IssueDraft) -> CreatedIssueResult:
        """Create an issue after explicit human approval."""

    @abstractmethod
    async def health_check(self) -> tuple[bool, str]:
        """Return whether the integration is ready for live calls."""


class StubGitHubIssuesClient(GitHubIssuesClient):
    """Safe offline stub used during the foundation phase."""

    async def create_issue(self, draft: IssueDraft) -> CreatedIssueResult:
        return CreatedIssueResult(
            issue_number=None,
            url=None,
            is_mock=True,
            detail=(
                f"Stub mode: approved draft '{draft.title}' for '{draft.repository}' "
                "recorded without calling GitHub API."
            ),
        )

    async def health_check(self) -> tuple[bool, str]:
        return (
            False,
            "GitHub Issues integration is stubbed (external API calls disabled in foundation).",
        )

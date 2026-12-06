"""GitHub Issues REST integration and deterministic offline stub."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import httpx

from app.core.exceptions import GitHubIntegrationError


GITHUB_API_URL = "https://api.github.com"


@dataclass(frozen=True)
class IssueDraft:
    """Validated payload representing a human-approved GitHub issue draft."""

    repository: str
    title: str
    body: str
    labels: list[str]
    approval_granted: bool = False


@dataclass(frozen=True)
class GitHubIssue:
    """Safe subset of a GitHub issue returned by the REST API."""

    number: int
    title: str
    body: str
    state: str
    url: str
    labels: list[str]
    created_at: datetime | None
    updated_at: datetime | None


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
    async def list_issues(self, *, state: str = "open", per_page: int = 30) -> list[GitHubIssue]:
        """List issues from the configured repository."""

    @abstractmethod
    async def get_issue(self, issue_number: int) -> GitHubIssue:
        """Retrieve one issue from the configured repository."""

    @abstractmethod
    async def create_issue(self, draft: IssueDraft) -> CreatedIssueResult:
        """Create an issue after explicit human approval."""

    @abstractmethod
    async def health_check(self) -> tuple[bool, str]:
        """Return whether the integration is ready for live calls."""


class StubGitHubIssuesClient(GitHubIssuesClient):
    """Safe offline stub used during the foundation phase."""

    async def list_issues(self, *, state: str = "open", per_page: int = 30) -> list[GitHubIssue]:
        return []

    async def get_issue(self, issue_number: int) -> GitHubIssue:
        raise GitHubIntegrationError(
            "GitHub is in mock mode; no live issue data is available.",
            code="github_mock_mode",
            status_code=503,
        )

    async def create_issue(self, draft: IssueDraft) -> CreatedIssueResult:
        _require_approval(draft)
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
            "GitHub Issues integration is in mock mode; external API calls are disabled.",
        )


class GitHubIssuesApiClient(GitHubIssuesClient):
    """Minimal GitHub REST API client using a server-side bearer token."""

    def __init__(
        self,
        *,
        token: str | None,
        owner: str | None,
        repository: str | None,
        timeout_seconds: float = 15.0,
        transport: httpx.AsyncBaseTransport | None = None,
        base_url: str = GITHUB_API_URL,
    ) -> None:
        self._token = _usable_config_value(token)
        self._owner = _usable_config_value(owner)
        self._repository = _usable_config_value(repository)
        self._timeout = timeout_seconds
        self._transport = transport
        self._base_url = base_url.rstrip("/")

    @property
    def configured_repository(self) -> str | None:
        if self._owner and self._repository:
            return f"{self._owner}/{self._repository}"
        return None

    async def list_issues(self, *, state: str = "open", per_page: int = 30) -> list[GitHubIssue]:
        if state not in {"open", "closed", "all"}:
            raise GitHubIntegrationError(
                "GitHub issue state must be open, closed, or all.",
                code="github_invalid_request",
                status_code=422,
            )
        payload = await self._request(
            "GET",
            "/issues",
            params={"state": state, "per_page": per_page},
        )
        return [self._parse_issue(item) for item in payload]

    async def get_issue(self, issue_number: int) -> GitHubIssue:
        if issue_number < 1:
            raise GitHubIntegrationError(
                "Issue number must be positive.",
                code="github_invalid_request",
                status_code=422,
            )
        payload = await self._request("GET", f"/issues/{issue_number}")
        return self._parse_issue(payload)

    async def create_issue(self, draft: IssueDraft) -> CreatedIssueResult:
        _require_approval(draft)
        configured = self.configured_repository
        if configured is None:
            raise GitHubIntegrationError(
                "GitHub repository configuration is incomplete.",
                code="github_not_configured",
                status_code=503,
            )
        if draft.repository != configured:
            raise GitHubIntegrationError(
                "The approved action targets a repository different from the configured repository.",
                code="github_repository_mismatch",
                status_code=409,
            )
        payload = await self._request(
            "POST",
            "/issues",
            json={"title": draft.title, "body": draft.body, "labels": draft.labels},
        )
        return CreatedIssueResult(
            issue_number=payload.get("number"),
            url=payload.get("html_url"),
            is_mock=False,
            detail=f"Created GitHub issue #{payload.get('number')} in {configured}.",
        )

    async def health_check(self) -> tuple[bool, str]:
        if not self._token or not self.configured_repository:
            return False, "GitHub Issues integration is unconfigured."
        return True, f"GitHub Issues API configured for {self.configured_repository}."

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self._token or not self.configured_repository:
            raise GitHubIntegrationError(
                "GitHub token and repository configuration are required.",
                code="github_not_configured",
                status_code=503,
            )
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ForgeVoice/phase-4",
        }
        url = f"{self._base_url}/repos/{self._owner}/{self._repository}{path}"
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout, headers=headers, transport=self._transport
            ) as client:
                response = await client.request(method, url, **kwargs)
        except httpx.TimeoutException as exc:
            raise GitHubIntegrationError(
                "GitHub did not respond before the request timed out.",
                code="github_timeout",
                status_code=504,
            ) from exc
        except httpx.RequestError as exc:
            raise GitHubIntegrationError(
                "GitHub request failed. Please try again.",
                code="github_network_error",
                status_code=502,
            ) from exc

        if response.status_code >= 400:
            raise self._error_for_response(response)
        try:
            return response.json()
        except ValueError as exc:
            raise GitHubIntegrationError(
                "GitHub returned an invalid response.",
                code="github_invalid_response",
                status_code=502,
            ) from exc

    @staticmethod
    def _error_for_response(response: httpx.Response) -> GitHubIntegrationError:
        if response.status_code == 401:
            return GitHubIntegrationError(
                "GitHub authentication failed. Check the configured token.",
                code="github_authentication_error",
                status_code=502,
            )
        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            return GitHubIntegrationError(
                "GitHub rate limit reached. Please try again later.",
                code="github_rate_limited",
                status_code=429,
            )
        if response.status_code == 403:
            return GitHubIntegrationError(
                "GitHub denied access to this repository.",
                code="github_permission_denied",
                status_code=403,
            )
        if response.status_code == 404:
            return GitHubIntegrationError(
                "The configured GitHub repository or issue was not found.",
                code="github_not_found",
                status_code=404,
            )
        return GitHubIntegrationError(
            "GitHub rejected the request.",
            code="github_api_error",
            status_code=502,
        )

    @staticmethod
    def _parse_issue(payload: dict[str, Any]) -> GitHubIssue:
        labels = [
            label.get("name", "")
            for label in payload.get("labels", [])
            if label.get("name")
        ]
        return GitHubIssue(
            number=int(payload["number"]),
            title=str(payload.get("title", "")),
            body=str(payload.get("body") or ""),
            state=str(payload.get("state", "")),
            url=str(payload.get("html_url", "")),
            labels=labels,
            created_at=_parse_datetime(payload.get("created_at")),
            updated_at=_parse_datetime(payload.get("updated_at")),
        )


def _require_approval(draft: IssueDraft) -> None:
    if not draft.approval_granted:
        raise GitHubIntegrationError(
            "Explicit human approval is required before creating a GitHub issue.",
            code="github_approval_required",
            status_code=403,
        )


def _parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _usable_config_value(value: str | None) -> str | None:
    normalized = value.strip() if value else ""
    if not normalized or normalized.lower().startswith(
        ("your_", "replace_", "changeme")
    ):
        return None
    return normalized

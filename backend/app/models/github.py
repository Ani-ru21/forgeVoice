"""API schemas for safe GitHub issue reads."""

from datetime import datetime

from pydantic import BaseModel, Field


class GitHubIssueResponse(BaseModel):
    number: int
    title: str
    body: str
    state: str
    url: str
    labels: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class GitHubIssueListResponse(BaseModel):
    repository: str
    issues: list[GitHubIssueResponse] = Field(default_factory=list)

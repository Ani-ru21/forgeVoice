"""Knowledge source, citation, and conflict detection schemas."""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    """Supported engineering knowledge repository types."""

    RUNBOOK = "runbook"
    WIKI = "wiki"
    ARCHITECTURE_DOC = "architecture_doc"
    GITHUB_ISSUE = "github_issue"
    LAB_NOTE = "lab_note"


class KnowledgeSource(BaseModel):
    """Metadata for an indexed engineering document or ticket source."""

    source_id: str
    title: str
    source_type: SourceType
    version: str
    updated_at: datetime
    author: str
    url: str | None = None
    status: Literal["active", "deprecated", "superseded"] = "active"
    superseded_by: str | None = None
    summary: str


class Citation(BaseModel):
    """Grounded citation linking a claim to a versioned engineering source."""

    citation_id: str
    source_id: str
    title: str
    source_type: SourceType
    version: str
    section: str
    excerpt: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    updated_at: datetime
    is_outdated: bool = False


class ConflictNotice(BaseModel):
    """Represents a detected contradiction or version drift between sources."""

    conflict_id: str
    topic: str
    summary: str
    conflicting_source_ids: list[str] = Field(min_length=2)
    recommended_source_id: str | None = None
    severity: Literal["info", "warning", "high"] = "warning"


class KnowledgeSearchRequest(BaseModel):
    """Query payload for semantic + metadata knowledge retrieval."""

    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    include_deprecated: bool = False


class KnowledgeSearchResponse(BaseModel):
    """Structured retrieval response with citations and conflict notices."""

    query: str
    is_mock: bool = True
    citations: list[Citation] = Field(default_factory=list)
    conflicts: list[ConflictNotice] = Field(default_factory=list)

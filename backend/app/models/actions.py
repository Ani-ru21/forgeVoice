"""Proposed engineering action and human-approval workflow schemas."""

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Supported engineering actions proposed by ForgeVoice."""

    CREATE_GITHUB_ISSUE = "create_github_issue"
    UPDATE_RUNBOOK_NOTE = "update_runbook_note"


class ActionStatus(str, Enum):
    """Lifecycle states enforcing explicit human approval before execution."""

    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"


class ProposedAction(BaseModel):
    """Draft engineering action awaiting explicit human sign-off."""

    action_id: str
    action_type: ActionType
    title: str
    description: str
    target_repository: str | None = None
    labels: list[str] = Field(default_factory=list)
    source_citations: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    status: ActionStatus = ActionStatus.PENDING_APPROVAL
    requires_human_approval: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    review_note: str | None = None


class ActionDecisionRequest(BaseModel):
    """Human reviewer decision payload for approving or rejecting an action."""

    reviewer: str = Field(min_length=1, max_length=120)
    note: str | None = Field(default=None, max_length=1000)


class ActionDecisionResponse(BaseModel):
    """Result of an explicit human approval or rejection decision."""

    action: ProposedAction
    executed: bool = False
    message: str

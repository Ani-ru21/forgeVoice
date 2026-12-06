"""Human-in-the-loop proposed action registry and approval gate."""

from datetime import datetime, timezone

from app.core.exceptions import ActionStateError, ResourceNotFoundError
from app.integrations.github_issues import GitHubIssuesClient, IssueDraft
from app.models.actions import (
    ActionDecisionRequest,
    ActionDecisionResponse,
    ActionStatus,
    ActionType,
    ProposedAction,
)


class ActionApprovalService:
    """Manages proposed engineering actions with mandatory explicit human approval."""

    def __init__(
        self,
        github_client: GitHubIssuesClient,
        target_repository: str | None = None,
    ) -> None:
        self._github_client = github_client
        self._target_repository = target_repository
        self._actions: dict[str, ProposedAction] = {
            "ACT-101": ProposedAction(
                action_id="ACT-101",
                action_type=ActionType.CREATE_GITHUB_ISSUE,
                title="Update Legacy Bench Wiki v1.1 to match Rev-C 78C thermal limit",
                description=(
                    "SRC-WK-109 still lists an 85C thermal shutdown and 0ms 24V delay, "
                    "contradicting active Runbook SRC-RB-204 v2.4 (78C / 150ms). "
                    "Create an engineering tracking issue to archive or update the wiki."
                ),
                target_repository=target_repository or "forgevoice-org/lab-runbooks",
                labels=["documentation", "safety-limit", "conflict-detected"],
                source_citations=["SRC-RB-204", "SRC-WK-109"],
                evidence=[
                    "SRC-RB-204 v2.4 specifies a 78C cutoff and 150ms 24V delay.",
                    "SRC-WK-109 v1.1 specifies an outdated 85C cutoff and no delay.",
                ],
                status=ActionStatus.PENDING_APPROVAL,
                requires_human_approval=True,
            ),
            "ACT-102": ProposedAction(
                action_id="ACT-102",
                action_type=ActionType.CREATE_GITHUB_ISSUE,
                title="Add Rack B J4 termination checklist step to CAN bus debug SOP",
                description=(
                    "Link GitHub Issue #412 reproduction findings to the standard CAN "
                    "diagnostics SOP so lab engineers verify jumper J4 before swapping transceivers."
                ),
                target_repository=target_repository or "forgevoice-org/hil-diagnostics",
                labels=["can-bus", "sop-update"],
                source_citations=["SRC-GH-412"],
                evidence=[
                    "SRC-GH-412 reports CAN CRC drops when Rack B jumper J4 termination is open."
                ],
                status=ActionStatus.PENDING_APPROVAL,
                requires_human_approval=True,
            ),
        }

    def list_actions(self) -> list[ProposedAction]:
        """Return all proposed actions sorted by creation timestamp."""
        return sorted(self._actions.values(), key=lambda item: item.created_at)

    def get_action(self, action_id: str) -> ProposedAction:
        """Retrieve a proposed action or raise ResourceNotFoundError."""
        action = self._actions.get(action_id)
        if action is None:
            raise ResourceNotFoundError(f"Proposed action '{action_id}' not found.")
        return action

    async def approve_action(
        self, action_id: str, decision: ActionDecisionRequest
    ) -> ActionDecisionResponse:
        """Approve a pending action and pass it to GitHub exactly once."""
        action = self.get_action(action_id)
        if action.status != ActionStatus.PENDING_APPROVAL:
            raise ActionStateError(
                f"Action '{action_id}' cannot be approved from state '{action.status.value}'."
            )

        approved = action.model_copy(
            update={
                "status": ActionStatus.APPROVED,
                "reviewed_by": decision.reviewer,
                "reviewed_at": datetime.now(timezone.utc),
                "review_note": decision.note,
            }
        )

        evidence = "\n".join(f"- {item}" for item in approved.evidence)
        citations = ", ".join(approved.source_citations)
        result = await self._github_client.create_issue(
            IssueDraft(
                repository=approved.target_repository or "unconfigured/repo",
                title=approved.title,
                body=(
                    f"{approved.description}\n\n"
                    f"Supporting evidence:\n{evidence or '- Not provided'}\n\n"
                    f"Source citations: {citations or 'None provided'}"
                ),
                labels=approved.labels,
                approval_granted=True,
            )
        )

        # In foundation/stub mode, issue is NOT executed externally.
        final_action = (
            approved.model_copy(update={"status": ActionStatus.EXECUTED})
            if not result.is_mock
            else approved
        )
        self._actions[action_id] = final_action
        return ActionDecisionResponse(
            action=final_action,
            executed=not result.is_mock,
            message=result.detail,
        )

    async def reject_action(
        self, action_id: str, decision: ActionDecisionRequest
    ) -> ActionDecisionResponse:
        """Reject a pending action without calling any external integration."""
        action = self.get_action(action_id)
        if action.status != ActionStatus.PENDING_APPROVAL:
            raise ActionStateError(
                f"Action '{action_id}' cannot be rejected from state '{action.status.value}'."
            )

        rejected = action.model_copy(
            update={
                "status": ActionStatus.REJECTED,
                "reviewed_by": decision.reviewer,
                "reviewed_at": datetime.now(timezone.utc),
                "review_note": decision.note,
            }
        )
        self._actions[action_id] = rejected
        return ActionDecisionResponse(
            action=rejected,
            executed=False,
            message=f"Action '{action_id}' rejected by {decision.reviewer}.",
        )

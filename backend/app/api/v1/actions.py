"""Human-approved action endpoints under /api/v1/actions."""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_action_approval_service
from app.models.actions import (
    ActionDecisionRequest,
    ActionDecisionResponse,
    ProposedAction,
)
from app.services.action_approval import ActionApprovalService

router = APIRouter(prefix="/actions", tags=["actions"])


@router.get(
    "/proposals",
    response_model=list[ProposedAction],
    summary="List proposed engineering actions",
)
async def list_proposed_actions(
    service: ActionApprovalService = Depends(get_action_approval_service),
) -> list[ProposedAction]:
    """List draft actions waiting for or reviewed by a human engineer."""
    return service.list_actions()


@router.post(
    "/{action_id}/approve",
    response_model=ActionDecisionResponse,
    summary="Explicitly approve a proposed engineering action",
)
async def approve_proposed_action(
    action_id: str,
    decision: ActionDecisionRequest,
    service: ActionApprovalService = Depends(get_action_approval_service),
) -> ActionDecisionResponse:
    """Approve a pending action. In foundation mode, external calls remain stubbed."""
    return await service.approve_action(action_id, decision)


@router.post(
    "/{action_id}/reject",
    response_model=ActionDecisionResponse,
    summary="Explicitly reject a proposed engineering action",
)
async def reject_proposed_action(
    action_id: str,
    decision: ActionDecisionRequest,
    service: ActionApprovalService = Depends(get_action_approval_service),
) -> ActionDecisionResponse:
    """Reject a pending action without executing external side effects."""
    return await service.reject_action(action_id, decision)

"""Stubbed chat endpoints under /api/v1/chat."""

from uuid import uuid4

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    get_action_approval_service,
    get_gemini_live_service,
    get_knowledge_service,
)
from app.models.chat import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    MessageRole,
    VoiceState,
)
from app.services.action_approval import ActionApprovalService
from app.services.gemini_live import GeminiLiveService
from app.services.knowledge_retrieval import KnowledgeRetrievalService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/messages", response_model=ChatResponse, summary="Submit a mock text turn")
async def send_chat_message(
    payload: ChatRequest,
    gemini: GeminiLiveService = Depends(get_gemini_live_service),
    knowledge: KnowledgeRetrievalService = Depends(get_knowledge_service),
    actions: ActionApprovalService = Depends(get_action_approval_service),
) -> ChatResponse:
    """Process a query using stubbed Gemini Live and synthetic knowledge retrieval."""
    citations, conflicts = await knowledge.search(
        payload.content, top_k=3, include_deprecated=True
    )
    reply_text = await gemini.generate_stub_reply(
        session_id=payload.session_id,
        prompt=payload.content,
        language_hint=payload.language_hint,
    )

    message = ChatMessage(
        message_id=f"msg-{uuid4().hex[:8]}",
        session_id=payload.session_id,
        role=MessageRole.ASSISTANT,
        content=reply_text,
        language_hint=payload.language_hint,
        citations=citations,
        conflicts=conflicts,
    )

    return ChatResponse(
        session_id=payload.session_id,
        is_mock=True,
        voice_state=VoiceState.IDLE,
        message=message,
        proposed_actions=actions.list_actions(),
    )

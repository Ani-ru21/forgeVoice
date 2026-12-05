"""Conversation, chat message, and voice state schemas."""

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field

from app.models.actions import ProposedAction
from app.models.knowledge import Citation, ConflictNotice


class VoiceState(str, Enum):
    """Client and session voice pipeline states."""

    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"


class MessageRole(str, Enum):
    """Conversation turn participants."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatMessage(BaseModel):
    """A single conversation turn with optional citations and conflict alerts."""

    message_id: str
    session_id: str
    role: MessageRole
    content: str
    language_hint: str | None = Field(
        default=None,
        description="Optional detected language or code-switch tag (e.g., en, en-hi, en-kn).",
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    citations: list[Citation] = Field(default_factory=list)
    conflicts: list[ConflictNotice] = Field(default_factory=list)


class ChatRequest(BaseModel):
    """Input payload for submitting a text turn during foundation/stub testing."""

    session_id: str = Field(default="demo-session", min_length=1, max_length=100)
    content: str = Field(min_length=1, max_length=4000)
    language_hint: str | None = Field(default="en")


class ChatResponse(BaseModel):
    """Assistant response paired with citations, conflict notices, and proposed actions."""

    session_id: str
    is_mock: bool = True
    voice_state: VoiceState = VoiceState.IDLE
    message: ChatMessage
    proposed_actions: list[ProposedAction] = Field(default_factory=list)

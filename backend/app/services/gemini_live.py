"""Gemini Live audio-to-audio streaming service interface and foundation stub.

External Gemini Live API calls are intentionally deferred to a later phase.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models.chat import VoiceState


@dataclass(frozen=True)
class LiveSessionInfo:
    """Metadata describing a voice session state."""

    session_id: str
    model: str
    state: VoiceState
    is_mock: bool = True


class GeminiLiveService(ABC):
    """Contract for bidirectional Gemini Live audio streaming and barge-in handling."""

    @abstractmethod
    async def start_session(self, session_id: str) -> LiveSessionInfo:
        """Initialize or attach to a live streaming session."""

    @abstractmethod
    async def handle_interrupt(self, session_id: str) -> LiveSessionInfo:
        """Handle mid-sentence user barge-in by clearing output audio buffers."""

    @abstractmethod
    async def generate_stub_reply(
        self, session_id: str, prompt: str, language_hint: str | None = None
    ) -> str:
        """Return a deterministic text response without calling Gemini APIs."""

    @abstractmethod
    async def health_check(self) -> tuple[bool, str]:
        """Return readiness status for Gemini Live."""


class StubGeminiLiveService(GeminiLiveService):
    """Offline placeholder implementation for foundation verification."""

    def __init__(self, model_name: str) -> None:
        self._model_name = model_name

    async def start_session(self, session_id: str) -> LiveSessionInfo:
        return LiveSessionInfo(
            session_id=session_id,
            model=self._model_name,
            state=VoiceState.IDLE,
            is_mock=True,
        )

    async def handle_interrupt(self, session_id: str) -> LiveSessionInfo:
        return LiveSessionInfo(
            session_id=session_id,
            model=self._model_name,
            state=VoiceState.LISTENING,
            is_mock=True,
        )

    async def generate_stub_reply(
        self, session_id: str, prompt: str, language_hint: str | None = None
    ) -> str:
        lang = language_hint or "en"
        return (
            f"[Mock Response | session={session_id} | lang={lang}] "
            "Gemini Live is not connected in this foundation build. "
            f"Received engineering query: '{prompt[:160]}'."
        )

    async def health_check(self) -> tuple[bool, str]:
        return (
            False,
            f"Gemini Live ({self._model_name}) is stubbed; no external API calls active.",
        )

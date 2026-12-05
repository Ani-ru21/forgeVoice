"""Gemini text service contract, offline stub, and Developer API client.

Gemini Live audio remains intentionally out of scope for Phase 2. The existing
service boundary is retained so the text implementation can later coexist with
the Live audio implementation.
"""

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.core.exceptions import GeminiServiceError
from app.core.logging import get_logger
from app.models.chat import VoiceState

logger = get_logger(__name__)


@dataclass(frozen=True)
class LiveSessionInfo:
    """Metadata describing a voice session state."""

    session_id: str
    model: str
    state: VoiceState
    is_mock: bool = True


class GeminiLiveService(ABC):
    """Contract shared by the current text service and future Live service."""

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """Whether this service avoids external API calls."""

    @abstractmethod
    async def start_session(self, session_id: str) -> LiveSessionInfo:
        """Initialize or attach to a live streaming session."""

    @abstractmethod
    async def handle_interrupt(self, session_id: str) -> LiveSessionInfo:
        """Handle mid-sentence user barge-in by clearing output audio buffers."""

    @abstractmethod
    async def generate_reply(
        self, session_id: str, prompt: str, language_hint: str | None = None
    ) -> str:
        """Generate a text response for one conversation turn."""

    @abstractmethod
    async def health_check(self) -> tuple[bool, str]:
        """Return readiness status for Gemini Live."""


class StubGeminiLiveService(GeminiLiveService):
    """Offline placeholder implementation for foundation verification."""

    def __init__(self, model_name: str) -> None:
        self._model_name = model_name

    @property
    def is_mock(self) -> bool:
        return True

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

    async def generate_reply(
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


ClientFactory = Callable[..., Any]


class GeminiTextService(GeminiLiveService):
    """Google Gemini Developer API text-generation implementation."""

    def __init__(
        self,
        *,
        api_key: str | None,
        model_name: str,
        timeout_seconds: float = 30.0,
        client_factory: ClientFactory = genai.Client,
    ) -> None:
        normalized_key = api_key.strip() if api_key else ""
        self._api_key = (
            normalized_key
            if normalized_key and not normalized_key.lower().startswith(
                ("your_", "replace_", "changeme")
            )
            else None
        )
        self._model_name = model_name
        self._timeout_ms = int(timeout_seconds * 1000)
        self._client_factory = client_factory
        self._client: Any | None = None

    @property
    def is_mock(self) -> bool:
        return False

    async def start_session(self, session_id: str) -> LiveSessionInfo:
        return LiveSessionInfo(
            session_id=session_id,
            model=self._model_name,
            state=VoiceState.IDLE,
            is_mock=False,
        )

    async def handle_interrupt(self, session_id: str) -> LiveSessionInfo:
        return LiveSessionInfo(
            session_id=session_id,
            model=self._model_name,
            state=VoiceState.LISTENING,
            is_mock=False,
        )

    async def generate_reply(
        self, session_id: str, prompt: str, language_hint: str | None = None
    ) -> str:
        if not self._api_key:
            raise GeminiServiceError(
                "Gemini API key is not configured.",
                code="gemini_not_configured",
                status_code=503,
            )

        try:
            response = await self._get_client().aio.models.generate_content(
                model=self._model_name,
                contents=self._build_prompt(prompt, language_hint),
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=512,
                ),
            )
        except genai_errors.ClientError as exc:
            raise self._client_error(exc) from exc
        except genai_errors.ServerError as exc:
            logger.warning(
                "Gemini server failure for model %s (status=%s)",
                self._model_name,
                exc.code,
            )
            raise GeminiServiceError(
                "Gemini is temporarily unavailable. Please try again.",
                code="gemini_api_unavailable",
                status_code=502,
            ) from exc
        except (asyncio.TimeoutError, TimeoutError) as exc:
            logger.warning("Gemini request timed out for model %s", self._model_name)
            raise GeminiServiceError(
                "Gemini did not respond before the request timed out.",
                code="gemini_timeout",
                status_code=504,
            ) from exc
        except Exception as exc:
            if "timeout" in type(exc).__name__.lower():
                logger.warning("Gemini request timed out for model %s", self._model_name)
                raise GeminiServiceError(
                    "Gemini did not respond before the request timed out.",
                    code="gemini_timeout",
                    status_code=504,
                ) from exc
            logger.exception("Unexpected Gemini client failure for model %s", self._model_name)
            raise GeminiServiceError(
                "Gemini request failed. Please try again.",
                code="gemini_api_error",
                status_code=502,
            ) from exc

        text = getattr(response, "text", None)
        if not text or not text.strip():
            raise GeminiServiceError(
                "Gemini returned no text response.",
                code="gemini_empty_response",
                status_code=502,
            )
        return text.strip()

    async def health_check(self) -> tuple[bool, str]:
        if not self._api_key:
            return False, "Gemini text API is unconfigured; GEMINI_API_KEY is missing."
        return True, f"Gemini text API configured ({self._model_name})."

    def _get_client(self) -> Any:
        if self._client is None:
            self._client = self._client_factory(
                api_key=self._api_key,
                http_options=types.HttpOptions(timeout=self._timeout_ms),
            )
        return self._client

    @staticmethod
    def _build_prompt(prompt: str, language_hint: str | None) -> str:
        language = language_hint or "en"
        return (
            "You are ForgeVoice, an engineering knowledge assistant. "
            "Answer clearly and concisely. Do not invent source citations or actions. "
            f"The user's language hint is {language}.\n\nUser query:\n{prompt}"
        )

    @staticmethod
    def _client_error(exc: genai_errors.ClientError) -> GeminiServiceError:
        if exc.code in (401, 403):
            message = "Gemini authentication failed. Check GEMINI_API_KEY."
            code = "gemini_authentication_error"
            status_code = 502
        elif exc.code == 429:
            message = "Gemini rate limit reached. Please try again later."
            code = "gemini_rate_limited"
            status_code = 429
        else:
            message = "Gemini rejected the request. Please check the model and request."
            code = "gemini_request_error"
            status_code = 502
        logger.warning("Gemini client error for status %s", exc.code)
        return GeminiServiceError(message, code=code, status_code=status_code)

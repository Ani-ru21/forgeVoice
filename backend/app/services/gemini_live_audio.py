"""Native audio Gemini Live session boundary.

The browser never receives the Gemini credential. This module owns the SDK
session and exposes only small audio/control operations to the WebSocket route.
"""

import asyncio
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Callable
from uuid import uuid4

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.core.exceptions import GeminiServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)


class LiveAudioSession(ABC):
    """Minimal session interface used by the FastAPI relay and unit tests."""

    @abstractmethod
    async def send_audio(self, audio: bytes) -> None: ...

    @abstractmethod
    async def end_audio(self) -> None: ...

    @abstractmethod
    async def interrupt(self) -> None: ...

    @abstractmethod
    def receive(self) -> AsyncIterator[Any]: ...

    @abstractmethod
    async def close(self) -> None: ...


class GeminiSdkLiveAudioSession(LiveAudioSession):
    def __init__(self, session: Any, *, automatic_vad: bool = True) -> None:
        self._session = session
        self._automatic_vad = automatic_vad
        self._closed = False

    async def send_audio(self, audio: bytes) -> None:
        await self._session.send_realtime_input(
            audio=types.Blob(data=audio, mime_type="audio/pcm;rate=16000")
        )

    async def end_audio(self) -> None:
        await self._session.send_realtime_input(audio_stream_end=True)

    async def interrupt(self) -> None:
        # Gemini Live rejects ActivityStart when automatic server-side VAD is
        # enabled. Only emit manual activity_start when automatic VAD is off;
        # when automatic VAD is on, speech barge-in interrupts server-side and
        # the WebSocket relay suppresses stale playback for manual interrupts.
        if not self._automatic_vad:
            await self._session.send_realtime_input(activity_start=types.ActivityStart())

    async def receive(self) -> AsyncIterator[Any]:
        # google-genai's AsyncSession.receive() breaks after every turn_complete
        # (including interrupted turns). Re-enter receive() across turns so one
        # persistent Gemini Live session stays alive for the whole conversation.
        while not self._closed:
            yielded = False
            async for message in self._session.receive():
                yielded = True
                yield message
                if self._closed:
                    return
            if not yielded:
                return

    async def close(self) -> None:
        self._closed = True
        close = getattr(self._session, "close", None)
        if close:
            result = close()
            if asyncio.iscoroutine(result):
                await result


LiveClientFactory = Callable[..., Any]


class GeminiLiveAudioService:
    """Creates one persistent Gemini Live native-audio session per browser socket."""

    def __init__(
        self,
        *,
        api_key: str | None,
        model_name: str,
        timeout_seconds: float = 30.0,
        client_factory: LiveClientFactory = genai.Client,
    ) -> None:
        normalized = api_key.strip() if api_key else ""
        self._api_key = normalized if normalized and not normalized.lower().startswith(("your_", "replace_", "changeme")) else None
        self._model_name = model_name
        self._timeout_ms = int(timeout_seconds * 1000)
        self._client_factory = client_factory
        self._client: Any | None = None

    @property
    def model_name(self) -> str:
        return self._model_name

    def _get_client(self) -> Any:
        if self._client is None:
            if not self._api_key:
                raise GeminiServiceError("Gemini API key is not configured.", code="gemini_not_configured", status_code=503)
            self._client = self._client_factory(
                api_key=self._api_key,
                http_options=types.HttpOptions(
                    api_version="v1beta",
                    timeout=self._timeout_ms,
                ),
            )
        return self._client

    @asynccontextmanager
    async def session(self, session_id: str) -> AsyncIterator[LiveAudioSession]:
        del session_id  # Session identity is kept at the browser gateway boundary.
        try:
            config = types.LiveConnectConfig(
                response_modalities=["AUDIO"],
                system_instruction=(
                    "You are ForgeVoice, a concise engineering voice assistant. "
                    "Understand English, English-Hindi and English-Kannada code-switching. "
                    "Preserve technical identifiers such as Rev-C, CRC, 24V and J4. "
                    "If the user interrupts you mid-response, stop your previous point immediately. "
                    "If they paused without finishing a new question, briefly acknowledge naturally "
                    "(for example, 'Sorry, go ahead. I am listening.' or 'Did you want to add something?'), "
                    "otherwise respond directly to their new utterance in the same conversation."
                ),
                input_audio_transcription=types.AudioTranscriptionConfig(),
                output_audio_transcription=types.AudioTranscriptionConfig(),
                realtime_input_config=types.RealtimeInputConfig(
                    automatic_activity_detection=types.AutomaticActivityDetection(
                        silence_duration_ms=800,
                    )
                ),
            )
            async with self._get_client().aio.live.connect(
                model=self._model_name,
                config=config,
            ) as sdk_session:
                yield GeminiSdkLiveAudioSession(sdk_session)
        except genai_errors.ClientError as exc:
            status_code, detail = _safe_provider_error(exc, self._api_key)
            logger.warning(
                "Gemini Live client error for model %s (status=%s, detail=%s)",
                self._model_name,
                status_code or exc.code,
                detail,
            )
            raise GeminiServiceError("Gemini Live rejected the session.", code="gemini_live_client_error", status_code=502) from exc
        except genai_errors.ServerError as exc:
            status_code, detail = _safe_provider_error(exc, self._api_key)
            logger.warning(
                "Gemini Live server error for model %s (status=%s, detail=%s)",
                self._model_name,
                status_code or exc.code,
                detail,
            )
            raise GeminiServiceError("Gemini Live is temporarily unavailable.", code="gemini_live_server_error", status_code=502) from exc
        except (asyncio.TimeoutError, TimeoutError) as exc:
            raise GeminiServiceError("Gemini Live connection timed out.", code="gemini_live_timeout", status_code=504) from exc
        except GeminiServiceError:
            raise
        except Exception as exc:
            status_code, detail = _safe_provider_error(exc, self._api_key)
            logger.error(
                "Gemini Live session failure for model %s (status=%s, detail=%s)",
                self._model_name,
                status_code or "unknown",
                detail,
            )
            raise GeminiServiceError("Gemini Live could not start.", code="gemini_live_error", status_code=502) from exc

    async def health_check(self) -> tuple[bool, str]:
        if not self._api_key:
            return False, "Gemini Live is unconfigured; GEMINI_API_KEY is missing."
        return True, f"Gemini Live configured ({self._model_name})."


class StubGeminiLiveAudioService(GeminiLiveAudioService):
    """Offline service boundary; it never opens a Google connection."""

    def __init__(self, model_name: str) -> None:
        super().__init__(api_key=None, model_name=model_name)

    @asynccontextmanager
    async def session(self, session_id: str) -> AsyncIterator[LiveAudioSession]:
        del session_id
        raise GeminiServiceError("Gemini Live is disabled in mock mode.", code="gemini_live_mock_mode", status_code=503)


def _safe_provider_error(exc: Exception, api_key: str | None) -> tuple[int | None, str]:
    """Extract useful provider diagnostics while redacting the backend key."""
    response = getattr(exc, "response", None)
    status_code = getattr(exc, "status_code", None) or getattr(response, "status_code", None)
    detail = str(exc).replace(api_key, "[redacted]") if api_key else str(exc)
    return status_code, detail[:400]

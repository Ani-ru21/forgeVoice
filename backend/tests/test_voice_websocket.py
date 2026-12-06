"""WebSocket relay tests; all Gemini Live objects are local fakes."""

import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_gemini_live_audio_service
from app.core.exceptions import GeminiServiceError
from app.main import create_app
from app.services.gemini_live_audio import LiveAudioSession


class FakeSession(LiveAudioSession):
    def __init__(self, interrupted: bool = False, response_limit: int | None = None) -> None:
        self.audio: list[bytes] = []
        self.closed = False
        self.ready = False
        self.interrupted = interrupted
        self.response_limit = response_limit
        self.responses_seen = 0
        self.interrupt_calls = 0
        self.responses: asyncio.Queue[object | None] = asyncio.Queue()

    async def send_audio(self, audio: bytes) -> None:
        self.audio.append(audio)
        self.responses.put_nowait(self._response(interrupted=False))

    async def end_audio(self) -> None:
        self.ready = True

    async def interrupt(self) -> None:
        self.ready = True
        self.interrupt_calls += 1
        self.responses.put_nowait(self._response(interrupted=True))

    async def receive(self):
        while not self.closed:
            response = await self.responses.get()
            if response is None:
                return
            yield response
            self.responses_seen += 1
            if self.response_limit is not None and self.responses_seen >= self.response_limit:
                return

    @staticmethod
    def _response(
        *,
        interrupted: bool,
        pcm: bytes = b"native-response-pcm",
        turn_complete: bool = True,
        output_text: str | None = None,
    ) -> object:
        part = SimpleNamespace(inline_data=SimpleNamespace(data=pcm))
        content = SimpleNamespace(
            model_turn=None if interrupted else SimpleNamespace(parts=[part]),
            interrupted=interrupted,
            turn_complete=turn_complete,
            input_transcription=None,
            output_transcription=(
                SimpleNamespace(text=output_text) if output_text else None
            ),
        )
        return SimpleNamespace(server_content=content)

    async def close(self) -> None:
        self.closed = True
        self.responses.put_nowait(None)


class ScriptedTurnSession(LiveAudioSession):
    """Fake session with explicit scripted server events across multiple turns."""

    def __init__(self) -> None:
        self.audio: list[bytes] = []
        self.closed = False
        self.interrupt_calls = 0
        self.events: asyncio.Queue[object | None] = asyncio.Queue()
        self.turn_counter = 0

    async def send_audio(self, audio: bytes) -> None:
        self.audio.append(audio)
        self.turn_counter += 1
        if audio == b"first-question":
            # Stream two partial chunks so client can interrupt mid-response.
            self.events.put_nowait(
                FakeSession._response(
                    interrupted=False,
                    pcm=b"first-chunk-1",
                    turn_complete=False,
                    output_text="Starting long answer...",
                )
            )
        elif audio == b"follow-up-question":
            self.events.put_nowait(
                FakeSession._response(
                    interrupted=False,
                    pcm=b"second-answer-pcm",
                    turn_complete=True,
                    output_text="Sorry, go ahead. Here is the answer.",
                )
            )
        elif audio == b"third-question":
            self.events.put_nowait(
                FakeSession._response(
                    interrupted=False,
                    pcm=b"third-answer-pcm",
                    turn_complete=True,
                    output_text="Got it, continuing in the same session.",
                )
            )

    async def end_audio(self) -> None:
        pass

    async def interrupt(self) -> None:
        self.interrupt_calls += 1

    async def receive(self):
        while not self.closed:
            item = await self.events.get()
            if item is None:
                return
            yield item

    async def close(self) -> None:
        self.closed = True
        self.events.put_nowait(None)


class FakeService:
    def __init__(self, session: LiveAudioSession, error: Exception | None = None) -> None:
        self.session_instance = session
        self.error = error
        self.session_open_count = 0

    @asynccontextmanager
    async def session(self, session_id: str):
        del session_id
        self.session_open_count += 1
        if self.error:
            raise self.error
        try:
            yield self.session_instance
        finally:
            await self.session_instance.close()


@pytest.fixture()
def app():
    return create_app()


def test_voice_websocket_forwards_pcm_and_native_response(app) -> None:
    fake = FakeSession()
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(fake)
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            assert socket.receive_json()["type"] == "ready"
            socket.send_bytes(b"pcm-input")
            assert socket.receive_bytes() == b"native-response-pcm"
            assert socket.receive_json()["type"] == "turn_complete"
    assert fake.audio == [b"pcm-input"]
    assert fake.closed is True


def test_voice_websocket_keeps_one_session_for_multiple_turns(app) -> None:
    fake = FakeSession(response_limit=2)
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(fake)
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            assert socket.receive_json()["type"] == "ready"
            socket.send_bytes(b"first-turn")
            assert socket.receive_bytes() == b"native-response-pcm"
            assert socket.receive_json()["type"] == "turn_complete"
            socket.send_bytes(b"second-turn")
            assert socket.receive_bytes() == b"native-response-pcm"
            assert socket.receive_json()["type"] == "turn_complete"
    assert fake.audio == [b"first-turn", b"second-turn"]
    assert fake.closed is True


def test_voice_websocket_forwards_interrupt_control(app) -> None:
    fake = FakeSession()
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(fake)
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            assert socket.receive_json()["type"] == "ready"
            socket.send_json({"type": "interrupt"})
            assert socket.receive_json()["type"] == "interrupt_acknowledged"


def test_voice_websocket_forwards_gemini_interrupted_event(app) -> None:
    fake = FakeSession(interrupted=True)
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(fake)
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            assert socket.receive_json()["type"] == "ready"
            socket.send_json({"type": "interrupt"})
            assert socket.receive_json()["type"] == "interrupt_acknowledged"
            assert socket.receive_json()["type"] == "interrupted"


def test_voice_websocket_accepts_audio_after_interruption(app) -> None:
    fake = FakeSession(response_limit=3)
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(fake)
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            assert socket.receive_json()["type"] == "ready"
            socket.send_bytes(b"first-turn")
            assert socket.receive_bytes() == b"native-response-pcm"
            assert socket.receive_json()["type"] == "turn_complete"
            socket.send_json({"type": "interrupt"})
            assert socket.receive_json()["type"] == "interrupt_acknowledged"
            assert socket.receive_json()["type"] == "interrupted"
            socket.send_bytes(b"interruption-turn")
            assert socket.receive_bytes() == b"native-response-pcm"
            assert socket.receive_json()["type"] == "turn_complete"
    assert fake.audio == [b"first-turn", b"interruption-turn"]
    assert fake.closed is True


def test_voice_websocket_suppresses_stale_audio_and_survives_consecutive_interruptions(
    app,
) -> None:
    session = ScriptedTurnSession()
    service = FakeService(session)
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: service

    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            assert socket.receive_json()["type"] == "ready"

            # Turn 1 begins streaming mid-turn audio (not yet turn_complete).
            socket.send_bytes(b"first-question")
            assert socket.receive_json()["type"] == "output_transcript"
            assert socket.receive_bytes() == b"first-chunk-1"

            # User interrupts mid-response -> WebSocket and session stay open.
            socket.send_json({"type": "interrupt"})
            ack = socket.receive_json()
            assert ack["type"] == "interrupt_acknowledged"
            assert ack["generation"] == 1
            assert session.closed is False

            # Stale tail chunk + turn_complete from turn 1 must be suppressed.
            session.events.put_nowait(
                FakeSession._response(
                    interrupted=False,
                    pcm=b"stale-turn1-tail",
                    turn_complete=True,
                    output_text="stale text that must not appear",
                )
            )

            # User sends a new utterance after interruption on the SAME session.
            socket.send_bytes(b"follow-up-question")
            transcript_2 = socket.receive_json()
            assert transcript_2 == {
                "type": "output_transcript",
                "text": "Sorry, go ahead. Here is the answer.",
            }
            assert socket.receive_bytes() == b"second-answer-pcm"
            assert socket.receive_json()["type"] == "turn_complete"

            # Second consecutive interruption via server-VAD two-event sequence:
            # interrupted=True followed by turn_complete=True.
            session.events.put_nowait(
                FakeSession._response(
                    interrupted=True,
                    pcm=b"stale-barge-in-bytes",
                    turn_complete=False,
                )
            )
            interrupted_evt = socket.receive_json()
            assert interrupted_evt["type"] == "interrupted"
            assert interrupted_evt["generation"] == 2
            session.events.put_nowait(
                FakeSession._response(
                    interrupted=False,
                    pcm=b"should-not-play",
                    turn_complete=True,
                )
            )
            # Clear out any stale output by sending turn 3 on the exact same session.
            socket.send_bytes(b"third-question")
            transcript_3 = socket.receive_json()
            assert transcript_3 == {
                "type": "output_transcript",
                "text": "Got it, continuing in the same session.",
            }
            assert socket.receive_bytes() == b"third-answer-pcm"
            assert socket.receive_json()["type"] == "turn_complete"

            assert session.closed is False
            assert service.session_open_count == 1

    assert session.audio == [
        b"first-question",
        b"follow-up-question",
        b"third-question",
    ]
    assert session.interrupt_calls == 1
    assert session.closed is True


def test_voice_websocket_reports_live_session_error(app) -> None:
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(
        FakeSession(), RuntimeError("provider unavailable")
    )
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            message = socket.receive_json()
            assert message["type"] == "error"
            assert message["code"] == "voice_session_error"


def test_voice_websocket_cleans_up_on_gemini_service_error(app) -> None:
    session = ScriptedTurnSession()
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(
        session,
        GeminiServiceError("Live API disconnected", code="gemini_live_error", status_code=502),
    )
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            message = socket.receive_json()
            assert message["type"] == "error"
            assert message["code"] == "gemini_live_error"

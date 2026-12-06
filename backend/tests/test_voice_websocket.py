"""WebSocket relay tests; all Gemini Live objects are local fakes."""

from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_gemini_live_audio_service
from app.main import create_app
from app.services.gemini_live_audio import LiveAudioSession


class FakeSession(LiveAudioSession):
    def __init__(self, interrupted: bool = False, response_limit: int | None = None) -> None:
        import asyncio
        self.audio: list[bytes] = []
        self.closed = False
        self.ready = False
        self.interrupted = interrupted
        self.response_limit = response_limit
        self.responses_seen = 0
        self.responses: asyncio.Queue[object | None] = asyncio.Queue()

    async def send_audio(self, audio: bytes) -> None:
        self.audio.append(audio)
        self.responses.put_nowait(self._response(interrupted=False))

    async def end_audio(self) -> None:
        self.ready = True

    async def interrupt(self) -> None:
        self.ready = True
        self.responses.put_nowait(self._response(interrupted=True))

    async def receive(self):
        while not self.closed:
            response = await self.responses.get()
            if response is None:
                return
            yield response
            self.responses_seen += 1
            if self.response_limit is None or self.responses_seen >= self.response_limit:
                return

    @staticmethod
    def _response(*, interrupted: bool) -> object:
        part = SimpleNamespace(inline_data=SimpleNamespace(data=b"native-response-pcm"))
        content = SimpleNamespace(
            model_turn=None if interrupted else SimpleNamespace(parts=[part]),
            interrupted=interrupted,
            turn_complete=True,
            input_transcription=None,
            output_transcription=None,
        )
        return SimpleNamespace(server_content=content)

    async def close(self) -> None:
        self.closed = True
        self.responses.put_nowait(None)


class FakeService:
    def __init__(self, session: FakeSession, error: Exception | None = None) -> None:
        self.session_instance = session
        self.error = error

    @asynccontextmanager
    async def session(self, session_id: str):
        del session_id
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


def test_voice_websocket_reports_live_session_error(app) -> None:
    app.dependency_overrides[get_gemini_live_audio_service] = lambda: FakeService(
        FakeSession(), RuntimeError("provider unavailable")
    )
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/voice/ws") as socket:
            message = socket.receive_json()
            assert message["type"] == "error"
            assert message["code"] == "voice_session_error"

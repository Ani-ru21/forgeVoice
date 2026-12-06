"""Unit tests for the native Live client boundary without network calls."""

import asyncio
from types import SimpleNamespace

from app.services.gemini_live_audio import (
    GeminiLiveAudioService,
    GeminiSdkLiveAudioSession,
)


def test_live_client_uses_v1beta_api_version() -> None:
    captured: dict[str, object] = {}

    def fake_client(**kwargs: object) -> object:
        captured.update(kwargs)
        return object()

    service = GeminiLiveAudioService(
        api_key="test-key",
        model_name="gemini-3.8-live",
        client_factory=fake_client,
    )

    service._get_client()

    http_options = captured["http_options"]
    assert http_options.api_version == "v1beta"
    assert http_options.timeout == 30_000


class _SingleTurnBreakingSdkSession:
    """Mirrors google-genai AsyncSession.receive(), which breaks on turn_complete."""

    def __init__(self, turns: list[list[object]]) -> None:
        self._turns = list(turns)
        self.realtime_inputs: list[dict[str, object]] = []
        self.closed = False

    async def send_realtime_input(self, **kwargs: object) -> None:
        self.realtime_inputs.append(kwargs)

    async def receive(self):
        if not self._turns:
            return
        for item in self._turns.pop(0):
            yield item
            if getattr(getattr(item, "server_content", None), "turn_complete", False):
                break

    async def close(self) -> None:
        self.closed = True


def _server_event(
    *,
    pcm: bytes | None = None,
    interrupted: bool = False,
    turn_complete: bool = False,
) -> object:
    part = SimpleNamespace(inline_data=SimpleNamespace(data=pcm)) if pcm else None
    return SimpleNamespace(
        server_content=SimpleNamespace(
            model_turn=SimpleNamespace(parts=[part]) if part else None,
            interrupted=interrupted,
            turn_complete=turn_complete,
            input_transcription=None,
            output_transcription=None,
        )
    )


def test_sdk_session_receive_continues_across_turns_and_interruptions() -> None:
    sdk = _SingleTurnBreakingSdkSession(
        turns=[
            [
                _server_event(pcm=b"turn1-chunk1"),
                _server_event(interrupted=True, turn_complete=True),
            ],
            [
                _server_event(pcm=b"turn2-ack"),
                _server_event(interrupted=True, turn_complete=True),
            ],
            [
                _server_event(pcm=b"turn3-answer", turn_complete=True),
            ],
        ]
    )
    wrapper = GeminiSdkLiveAudioSession(sdk, automatic_vad=True)

    async def collect() -> list[object]:
        items: list[object] = []
        async for msg in wrapper.receive():
            items.append(msg)
        return items

    received = asyncio.run(collect())
    assert len(received) == 5
    assert received[1].server_content.interrupted is True
    assert received[3].server_content.interrupted is True
    assert received[4].server_content.model_turn.parts[0].inline_data.data == b"turn3-answer"
    assert sdk.closed is False


def test_sdk_session_interrupt_skips_activity_start_when_automatic_vad_enabled() -> None:
    auto_sdk = _SingleTurnBreakingSdkSession(turns=[])
    manual_sdk = _SingleTurnBreakingSdkSession(turns=[])

    auto_session = GeminiSdkLiveAudioSession(auto_sdk, automatic_vad=True)
    manual_session = GeminiSdkLiveAudioSession(manual_sdk, automatic_vad=False)

    asyncio.run(auto_session.interrupt())
    asyncio.run(manual_session.interrupt())

    assert auto_sdk.realtime_inputs == []
    assert len(manual_sdk.realtime_inputs) == 1
    assert "activity_start" in manual_sdk.realtime_inputs[0]

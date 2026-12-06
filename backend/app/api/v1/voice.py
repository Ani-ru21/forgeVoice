"""Browser-to-Gemini native audio WebSocket relay."""

import base64
import json
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import anyio
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.api.dependencies import get_gemini_live_audio_service
from app.core.exceptions import GeminiServiceError
from app.services.gemini_live_audio import GeminiLiveAudioService, LiveAudioSession

router = APIRouter(prefix="/voice", tags=["voice"])


@dataclass
class _VoiceRelayState:
    """Tracks active assistant turn and playback generation for one WebSocket."""

    model_turn_active: bool = False
    suppress_active_turn: bool = False
    awaiting_interrupted_turn_complete: bool = False
    playback_generation: int = 0


@router.websocket("/ws")
async def native_audio_websocket(
    websocket: WebSocket,
    service: GeminiLiveAudioService = Depends(get_gemini_live_audio_service),
) -> None:
    """Relay raw PCM between one browser and one persistent Gemini Live session."""
    await websocket.accept()
    session_id = uuid4().hex[:12]
    state = _VoiceRelayState()
    try:
        async with service.session(session_id) as session:
            await websocket.send_json(
                {
                    "type": "ready",
                    "session_id": session_id,
                    "sample_rate": 24000,
                }
            )
            async with anyio.create_task_group() as tg:
                async def run_sender() -> None:
                    try:
                        await _forward_browser_audio(websocket, session, state)
                    finally:
                        tg.cancel_scope.cancel()

                async def run_receiver() -> None:
                    try:
                        await _forward_gemini_events(websocket, session, state)
                    finally:
                        tg.cancel_scope.cancel()

                tg.start_soon(run_sender)
                tg.start_soon(run_receiver)
    except WebSocketDisconnect:
        pass
    except GeminiServiceError as exc:
        try:
            await websocket.send_json(
                {"type": "error", "code": exc.code, "message": str(exc)}
            )
            await websocket.close(code=1011)
        except Exception:
            pass
    except Exception:
        try:
            await websocket.send_json(
                {
                    "type": "error",
                    "code": "voice_session_error",
                    "message": "The voice session ended unexpectedly.",
                }
            )
            await websocket.close(code=1011)
        except Exception:
            pass


async def _forward_browser_audio(
    websocket: WebSocket,
    session: LiveAudioSession,
    state: _VoiceRelayState,
) -> None:
    try:
        while True:
            message = await websocket.receive()
            if message.get("type") == "websocket.disconnect":
                return
            if message.get("bytes") is not None:
                audio = message["bytes"]
                if len(audio) > 128 * 1024:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "code": "audio_chunk_too_large",
                            "message": "Audio chunks must be at most 128 KB.",
                        }
                    )
                    continue
                await session.send_audio(audio)
                continue
            text = message.get("text")
            if not text:
                continue
            try:
                event = json.loads(text)
            except ValueError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "code": "invalid_event",
                        "message": "Expected a JSON control event.",
                    }
                )
                continue
            event_type = event.get("type")
            if event_type == "audio_end":
                await session.end_audio()
            elif event_type == "interrupt":
                await session.interrupt()
                state.playback_generation += 1
                if state.model_turn_active:
                    state.suppress_active_turn = True
                await websocket.send_json(
                    {
                        "type": "interrupt_acknowledged",
                        "generation": state.playback_generation,
                    }
                )
            elif event_type == "close":
                return
    except WebSocketDisconnect:
        return


async def _forward_gemini_events(
    websocket: WebSocket,
    session: LiveAudioSession,
    state: _VoiceRelayState,
) -> None:
    async for response in session.receive():
        content: Any = getattr(response, "server_content", None)
        if not content:
            continue

        interrupted = bool(getattr(content, "interrupted", False))
        turn_complete = bool(getattr(content, "turn_complete", False))

        if interrupted:
            state.model_turn_active = False
            state.suppress_active_turn = False
            state.awaiting_interrupted_turn_complete = not turn_complete
            state.playback_generation += 1
            await websocket.send_json(
                {
                    "type": "interrupted",
                    "generation": state.playback_generation,
                }
            )

        input_transcription = getattr(content, "input_transcription", None)
        if input_transcription and getattr(input_transcription, "text", None):
            await websocket.send_json(
                {"type": "input_transcript", "text": input_transcription.text}
            )

        if (
            not interrupted
            and not state.suppress_active_turn
            and not state.awaiting_interrupted_turn_complete
        ):
            output_transcription = getattr(content, "output_transcription", None)
            if output_transcription and getattr(output_transcription, "text", None):
                if not turn_complete:
                    state.model_turn_active = True
                await websocket.send_json(
                    {"type": "output_transcript", "text": output_transcription.text}
                )

            model_turn = getattr(content, "model_turn", None)
            if model_turn:
                for part in getattr(model_turn, "parts", []) or []:
                    inline_data = getattr(part, "inline_data", None)
                    data = getattr(inline_data, "data", None) if inline_data else None
                    if data:
                        if not turn_complete:
                            state.model_turn_active = True
                        if isinstance(data, str):
                            data = base64.b64decode(data)
                        await websocket.send_bytes(data)

        # Gemini may emit interrupted=True and turn_complete=True on the same
        # server_content or on two consecutive messages. Either way, treat the
        # turn boundary as an interruption rather than normal completion, and
        # remain connected in the same session for the user's next utterance.
        if turn_complete:
            was_interrupted_or_suppressed = (
                interrupted
                or state.suppress_active_turn
                or state.awaiting_interrupted_turn_complete
            )
            state.model_turn_active = False
            state.suppress_active_turn = False
            state.awaiting_interrupted_turn_complete = False
            if not was_interrupted_or_suppressed:
                await websocket.send_json({"type": "turn_complete"})

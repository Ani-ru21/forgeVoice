"""Browser-to-Gemini native audio WebSocket relay."""

import asyncio
import base64
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.api.dependencies import get_gemini_live_audio_service
from app.core.exceptions import GeminiServiceError
from app.services.gemini_live_audio import GeminiLiveAudioService, LiveAudioSession

router = APIRouter(prefix="/voice", tags=["voice"])


@router.websocket("/ws")
async def native_audio_websocket(
    websocket: WebSocket,
    service: GeminiLiveAudioService = Depends(get_gemini_live_audio_service),
) -> None:
    """Relay raw PCM between one browser and one persistent Gemini Live session."""
    await websocket.accept()
    session_id = uuid4().hex[:12]
    try:
        async with service.session(session_id) as session:
            await websocket.send_json({"type": "ready", "session_id": session_id, "sample_rate": 24000})
            sender = asyncio.create_task(_forward_browser_audio(websocket, session))
            receiver = asyncio.create_task(_forward_gemini_events(websocket, session))
            done, pending = await asyncio.wait(
                {sender, receiver}, return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            for task in done:
                error = task.exception()
                if error and not isinstance(error, WebSocketDisconnect):
                    raise error
    except WebSocketDisconnect:
        pass
    except GeminiServiceError as exc:
        try:
            await websocket.send_json({"type": "error", "code": exc.code, "message": str(exc)})
            await websocket.close(code=1011)
        except Exception:
            pass
    except Exception:
        try:
            await websocket.send_json({"type": "error", "code": "voice_session_error", "message": "The voice session ended unexpectedly."})
            await websocket.close(code=1011)
        except Exception:
            pass


async def _forward_browser_audio(websocket: WebSocket, session: LiveAudioSession) -> None:
    while True:
        message = await websocket.receive()
        if message.get("type") == "websocket.disconnect":
            raise WebSocketDisconnect()
        if message.get("bytes") is not None:
            audio = message["bytes"]
            if len(audio) > 128 * 1024:
                await websocket.send_json({"type": "error", "code": "audio_chunk_too_large", "message": "Audio chunks must be at most 128 KB."})
                continue
            await session.send_audio(audio)
            continue
        text = message.get("text")
        if not text:
            continue
        try:
            import json
            event = json.loads(text)
        except ValueError:
            await websocket.send_json({"type": "error", "code": "invalid_event", "message": "Expected a JSON control event."})
            continue
        event_type = event.get("type")
        if event_type == "audio_end":
            await session.end_audio()
        elif event_type == "interrupt":
            await session.interrupt()
            await websocket.send_json({"type": "interrupt_acknowledged"})
        elif event_type == "close":
            return


async def _forward_gemini_events(websocket: WebSocket, session: LiveAudioSession) -> None:
    async for response in session.receive():
        content: Any = getattr(response, "server_content", None)
        if not content:
            continue
        interrupted = bool(getattr(content, "interrupted", False))
        if interrupted:
            await websocket.send_json({"type": "interrupted"})
        input_transcription = getattr(content, "input_transcription", None)
        if input_transcription and getattr(input_transcription, "text", None):
            await websocket.send_json({"type": "input_transcript", "text": input_transcription.text})
        output_transcription = getattr(content, "output_transcription", None)
        if output_transcription and getattr(output_transcription, "text", None):
            await websocket.send_json({"type": "output_transcript", "text": output_transcription.text})
        model_turn = getattr(content, "model_turn", None)
        if model_turn:
            for part in getattr(model_turn, "parts", []) or []:
                inline_data = getattr(part, "inline_data", None)
                data = getattr(inline_data, "data", None) if inline_data else None
                if data:
                    if isinstance(data, str):
                        data = base64.b64decode(data)
                    await websocket.send_bytes(data)
        # Gemini may mark an interrupted model turn as complete as part of the
        # same server event. Interruption is a playback boundary, not a new
        # user-session boundary, so the client only needs the interruption
        # signal and should remain connected for the next audio turn.
        if getattr(content, "turn_complete", False) and not interrupted:
            await websocket.send_json({"type": "turn_complete"})

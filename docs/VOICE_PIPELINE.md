# ForgeVoice — Voice Pipeline Design

> **Status**: Phase 6A implements the browser microphone → FastAPI WebSocket → Gemini Live → browser native-audio path. RAG/tool calling and durable voice transcripts remain out of scope.

## 1. End-to-End Audio Streaming Flow

```
[Browser Mic]
   |  getUserMedia (echoCancellation, noiseSuppression, autoGainControl)
   v
[AudioWorklet Capture] --(16 kHz mono 16-bit PCM frames, ~20-40 ms chunks)-->
   |
[WebSocket /api/v1/voice/ws]
   |
   v
[FastAPI Voice Gateway] ---> [Gemini Live Bidirectional Session]
   |                                    |
   | <---(24 kHz PCM audio + transcripts + tool_call events)---
   v
[Browser Playback Ring Buffer] ---> [AudioWorklet Speaker Output]
```

The implemented endpoint is `/api/v1/voice/ws`. Browser binary frames are raw
16 kHz mono PCM (`audio/pcm;rate=16000`); Gemini audio parts are forwarded as
24 kHz PCM binary frames. JSON control events are `start`, `audio_end`,
`interrupt`, and `close`.

## 2. Audio Buffering & Latency Control
- **Uplink Chunking**: The capture worklet resamples microphone input to 16 kHz and emits 640-sample (40 ms) signed 16-bit PCM frames.
- **Downlink Playback**: The playback worklet consumes 24 kHz signed 16-bit PCM frames through a bounded queue of 20 chunks. It clears the queue immediately on interruption.
- **Backpressure**: Stale assistant output is suppressed by the backend relay generation state and the frontend state machine; the FastAPI event loop does not perform synchronous provider I/O.

## 3. VAD, Pauses & Mid-Sentence Barge-In
Gemini Live automatic activity detection is configured with an 800 ms silence window. Microphone capture remains active for the whole browser session; user turn completion is not session completion.

Mid-sentence interruption works as follows:
  1. The frontend immediately clears its playback worklet queue and sends an `interrupt` control event while leaving capture and the WebSocket active.
  2. The backend increments the playback generation, suppresses stale output from the active model turn, and acknowledges the control event.
  3. Gemini server-side VAD emits interruption/turn events. The relay forwards the interruption but keeps the same Live session open for the next utterance.
  4. New PCM continues over the same browser socket; the next model response is played only after the interrupted generation is no longer active.

The implementation does not use local speech-to-text or a separate text-to-speech pipeline.

## 4. Noisy Engineering Lab Mitigations
- Enable browser WebRTC audio constraints (`echoCancellation: true`, `noiseSuppression: true`, `autoGainControl: true`) to suppress fan noise, power-supply hum, and speaker feedback.
- Provide an adaptive noise-floor calibration mode and a **Push-to-Talk / Hold-to-Speak** fallback when working beside loud CNC/HIL rigs.
- Require acoustic echo cancellation before enabling full-duplex barge-in so ForgeVoice's own speaker output does not self-trigger VAD.

## 5. Code-Switched Queries (English, EN-HI, EN-KN)
- Configure Gemini Live system instructions to expect natural technical code-switching (e.g., *"Bench 3 pe Rev-C board ka thermal limit kya hai?"* or *"Rack B CAN bus alli CRC error bartha ide"*), preserving English technical nouns (`Rev-C`, `CRC`, `24V`, `J4`) verbatim for downstream RAG retrieval.

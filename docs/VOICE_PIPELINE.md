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
- **Uplink Chunking**: Capture frames at 16 kHz PCM in 20–40 ms slices (`320–640` samples) to keep end-to-end streaming latency low without flooding WebSocket frames.
- **Downlink Jitter Buffer**: Maintain a small client-side ring buffer (target ~80–120 ms pre-buffer) in an `AudioWorkletProcessor` so minor network jitter does not cause audible clicks.
- **Backpressure**: Drop stale outbound audio frames only during explicit session reset or barge-in; never block the FastAPI event loop with synchronous I/O.

## 3. VAD, Pauses & Mid-Sentence Barge-In
Engineers routinely pause to read oscilloscope values or interrupt when the assistant goes down the wrong branch:
- **Graceful Pauses**: Configure Gemini Live server VAD with an engineering-lab hangover window (e.g., 600–900 ms) plus client-side speech-state telemetry so brief thinking pauses do not prematurely cut off a question.
- **Mid-Sentence Barge-In**:
  1. When the client is in `speaking` state and local VAD (or user push-to-interrupt) detects sustained speech above threshold, the client **immediately flushes** its local playback ring buffer for sub-100 ms perceived stop time.
  2. The client emits a `client_interrupt` event over the WebSocket.
  3. `GeminiLiveService.handle_interrupt()` cancels pending downstream audio forwarding for the interrupted turn, marks the partial assistant turn as `wasInterrupted`, and transitions state back to `listening`.

## 4. Noisy Engineering Lab Mitigations
- Enable browser WebRTC audio constraints (`echoCancellation: true`, `noiseSuppression: true`, `autoGainControl: true`) to suppress fan noise, power-supply hum, and speaker feedback.
- Provide an adaptive noise-floor calibration mode and a **Push-to-Talk / Hold-to-Speak** fallback when working beside loud CNC/HIL rigs.
- Require acoustic echo cancellation before enabling full-duplex barge-in so ForgeVoice's own speaker output does not self-trigger VAD.

## 5. Code-Switched Queries (English, EN-HI, EN-KN)
- Configure Gemini Live system instructions to expect natural technical code-switching (e.g., *"Bench 3 pe Rev-C board ka thermal limit kya hai?"* or *"Rack B CAN bus alli CRC error bartha ide"*), preserving English technical nouns (`Rev-C`, `CRC`, `24V`, `J4`) verbatim for downstream RAG retrieval.

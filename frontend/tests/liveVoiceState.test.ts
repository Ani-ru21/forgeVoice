import assert from "node:assert/strict";
import test from "node:test";
import {
  ACKNOWLEDGEMENT_FALLBACKS,
  createInitialLiveVoiceState,
  deriveLiveVoiceStatus,
  reduceLiveVoiceEvent,
} from "../src/hooks/liveVoiceState.ts";

test("voice state machine covers all 7 states and survives multiple interruptions", () => {
  let state = createInitialLiveVoiceState();
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "offline");

  state = reduceLiveVoiceEvent(state, { type: "START_REQUESTED" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "connecting");

  state = reduceLiveVoiceEvent(state, { type: "WS_OPEN" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "connecting");

  state = reduceLiveVoiceEvent(state, { type: "SERVER_READY" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "listening");

  state = reduceLiveVoiceEvent(state, { type: "SERVER_INPUT_TRANSCRIPT", text: "What is the Rev-C limit?" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "processing");

  state = reduceLiveVoiceEvent(state, { type: "AUDIO_CHUNK_RECEIVED" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "speaking");

  // Interrupt 1: transitions Speaking -> Listening (NEVER Offline) and suppresses stale audio until ack.
  state = reduceLiveVoiceEvent(state, { type: "USER_INTERRUPT" }).state;
  assert.equal(state.connectionState, "connected");
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "listening");
  assert.equal(state.suppressAudioUntilAck, true);

  // Stale in-flight audio from turn 1 must not flip state back to speaking.
  state = reduceLiveVoiceEvent(state, { type: "AUDIO_CHUNK_RECEIVED" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "listening");

  // Ack clears suppression, connection stays active.
  state = reduceLiveVoiceEvent(state, { type: "SERVER_INTERRUPT_ACKNOWLEDGED" }).state;
  assert.equal(state.suppressAudioUntilAck, false);
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "listening");

  // Fallback acknowledgement applies only when no real activity arrived.
  state = reduceLiveVoiceEvent(state, {
    type: "INTERRUPTION_ACK_FALLBACK",
    text: ACKNOWLEDGEMENT_FALLBACKS[0],
  }).state;
  assert.equal(state.outputTranscript, ACKNOWLEDGEMENT_FALLBACKS[0]);

  // New user turn arrives and Gemini responds.
  state = reduceLiveVoiceEvent(state, { type: "SERVER_INPUT_TRANSCRIPT", text: "Check Device B instead." }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "processing");
  state = reduceLiveVoiceEvent(state, { type: "AUDIO_CHUNK_RECEIVED" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "speaking");

  // Interrupt 2 via server VAD.
  state = reduceLiveVoiceEvent(state, { type: "SERVER_INTERRUPTED" }).state;
  assert.equal(state.connectionState, "connected");
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "listening");

  // Gemini responds and completes normally.
  state = reduceLiveVoiceEvent(state, { type: "AUDIO_CHUNK_RECEIVED" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "speaking");
  state = reduceLiveVoiceEvent(state, { type: "SERVER_TURN_COMPLETE" }).state;
  assert.equal(deriveLiveVoiceStatus(state.connectionState, state.voiceState), "listening");
});

test("unexpected drop transitions to reconnecting then error/cleanup, and fatal errors stay error", () => {
  let state = createInitialLiveVoiceState();
  state = reduceLiveVoiceEvent(state, { type: "START_REQUESTED" }).state;
  state = reduceLiveVoiceEvent(state, { type: "SERVER_READY" }).state;

  // Unexpected abnormal WebSocket close triggers bounded reconnect without cleanup.
  const firstDrop = reduceLiveVoiceEvent(state, {
    type: "WS_CLOSED",
    manualStop: false,
    clean: false,
  });
  assert.equal(firstDrop.shouldReconnect, true);
  assert.equal(firstDrop.shouldCleanup, false);
  assert.equal(
    deriveLiveVoiceStatus(firstDrop.state.connectionState, firstDrop.state.voiceState),
    "reconnecting"
  );

  // Exhausting reconnect attempts transitions to error and runs cleanup.
  const secondDrop = reduceLiveVoiceEvent(firstDrop.state, {
    type: "WS_CLOSED",
    manualStop: false,
    clean: false,
  });
  assert.equal(secondDrop.shouldReconnect, true);
  const finalDrop = reduceLiveVoiceEvent(secondDrop.state, {
    type: "WS_CLOSED",
    manualStop: false,
    clean: false,
  });
  assert.equal(finalDrop.shouldReconnect, false);
  assert.equal(finalDrop.shouldCleanup, true);
  assert.equal(
    deriveLiveVoiceStatus(finalDrop.state.connectionState, finalDrop.state.voiceState),
    "error"
  );

  // Server error followed by WebSocket close preserves error instead of reverting to offline.
  let errState = reduceLiveVoiceEvent(createInitialLiveVoiceState(), {
    type: "SERVER_ERROR",
    message: "Live session rejected.",
  }).state;
  const afterErrorClose = reduceLiveVoiceEvent(errState, {
    type: "WS_CLOSED",
    manualStop: false,
    clean: false,
  });
  assert.equal(afterErrorClose.shouldCleanup, true);
  assert.equal(afterErrorClose.shouldReconnect, false);
  assert.equal(
    deriveLiveVoiceStatus(
      afterErrorClose.state.connectionState,
      afterErrorClose.state.voiceState
    ),
    "error"
  );
  assert.equal(afterErrorClose.state.error, "Live session rejected.");
});

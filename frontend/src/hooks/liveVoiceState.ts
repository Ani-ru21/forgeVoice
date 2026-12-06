import type { VoiceState } from "../types/workspace.ts";

export type LiveConnectionState =
  | "offline"
  | "connecting"
  | "connected"
  | "reconnecting"
  | "error";

export type LiveVoiceStatus =
  | "offline"
  | "connecting"
  | "listening"
  | "processing"
  | "speaking"
  | "reconnecting"
  | "error";

export const MAX_RECONNECT_ATTEMPTS = 2;

export const ACKNOWLEDGEMENT_FALLBACKS = [
  "Sorry, go ahead. I'm listening.",
  "Oh, did you want to add something?",
  "Did you want to ask something?",
] as const;

export interface LiveVoiceMachineState {
  connectionState: LiveConnectionState;
  voiceState: VoiceState;
  error: string | null;
  inputTranscript: string;
  outputTranscript: string;
  wasReady: boolean;
  reconnectAttempts: number;
  suppressAudioUntilAck: boolean;
  hasRealTurnActivity: boolean;
  interruptionCount: number;
}

export type LiveVoiceEvent =
  | { type: "START_REQUESTED" }
  | { type: "WS_OPEN" }
  | { type: "SERVER_READY" }
  | { type: "AUDIO_CHUNK_RECEIVED" }
  | { type: "USER_INTERRUPT" }
  | { type: "SERVER_INTERRUPT_ACKNOWLEDGED" }
  | { type: "SERVER_INTERRUPTED" }
  | { type: "SERVER_INPUT_TRANSCRIPT"; text: string }
  | { type: "SERVER_OUTPUT_TRANSCRIPT"; text: string }
  | { type: "SERVER_TURN_COMPLETE" }
  | { type: "INTERRUPTION_ACK_FALLBACK"; text: string }
  | { type: "MANUAL_STOP" }
  | { type: "SERVER_ERROR"; message: string }
  | { type: "WS_CLOSED"; manualStop: boolean; clean: boolean };

export interface LiveVoiceTransitionResult {
  state: LiveVoiceMachineState;
  shouldReconnect: boolean;
  shouldCleanup: boolean;
}

export function createInitialLiveVoiceState(): LiveVoiceMachineState {
  return {
    connectionState: "offline",
    voiceState: "idle",
    error: null,
    inputTranscript: "",
    outputTranscript: "",
    wasReady: false,
    reconnectAttempts: 0,
    suppressAudioUntilAck: false,
    hasRealTurnActivity: false,
    interruptionCount: 0,
  };
}

export function deriveLiveVoiceStatus(
  connectionState: LiveConnectionState,
  voiceState: VoiceState
): LiveVoiceStatus {
  if (connectionState === "connected") {
    return voiceState === "idle" ? "listening" : voiceState;
  }
  return connectionState;
}

export function reduceLiveVoiceEvent(
  state: LiveVoiceMachineState,
  event: LiveVoiceEvent
): LiveVoiceTransitionResult {
  switch (event.type) {
    case "START_REQUESTED":
      return {
        state: {
          ...createInitialLiveVoiceState(),
          connectionState: "connecting",
          voiceState: "idle",
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "WS_OPEN":
      return {
        state: {
          ...state,
          connectionState:
            state.connectionState === "reconnecting" ? "reconnecting" : "connecting",
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "SERVER_READY":
      return {
        state: {
          ...state,
          connectionState: "connected",
          voiceState: "listening",
          error: null,
          wasReady: true,
          reconnectAttempts: 0,
          suppressAudioUntilAck: false,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "AUDIO_CHUNK_RECEIVED":
      if (state.suppressAudioUntilAck) {
        return { state, shouldReconnect: false, shouldCleanup: false };
      }
      return {
        state: {
          ...state,
          connectionState: "connected",
          voiceState: "speaking",
          hasRealTurnActivity: true,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "USER_INTERRUPT":
      if (state.connectionState !== "connected") {
        return { state, shouldReconnect: false, shouldCleanup: false };
      }
      return {
        state: {
          ...state,
          connectionState: "connected",
          voiceState: "listening",
          suppressAudioUntilAck: true,
          hasRealTurnActivity: false,
          interruptionCount: state.interruptionCount + 1,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "SERVER_INTERRUPT_ACKNOWLEDGED":
      return {
        state: {
          ...state,
          connectionState: "connected",
          voiceState: "listening",
          suppressAudioUntilAck: false,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "SERVER_INTERRUPTED":
      return {
        state: {
          ...state,
          connectionState: "connected",
          voiceState: "listening",
          suppressAudioUntilAck: false,
          hasRealTurnActivity: false,
          interruptionCount: state.interruptionCount + 1,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "SERVER_INPUT_TRANSCRIPT":
      return {
        state: {
          ...state,
          inputTranscript: event.text,
          voiceState: state.voiceState === "speaking" ? "speaking" : "processing",
          hasRealTurnActivity: true,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "SERVER_OUTPUT_TRANSCRIPT":
      if (state.suppressAudioUntilAck) {
        return { state, shouldReconnect: false, shouldCleanup: false };
      }
      return {
        state: {
          ...state,
          outputTranscript: event.text,
          hasRealTurnActivity: true,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "SERVER_TURN_COMPLETE":
      return {
        state: {
          ...state,
          connectionState: "connected",
          voiceState: "listening",
          suppressAudioUntilAck: false,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "INTERRUPTION_ACK_FALLBACK":
      if (
        state.connectionState !== "connected" ||
        state.voiceState !== "listening" ||
        state.hasRealTurnActivity
      ) {
        return { state, shouldReconnect: false, shouldCleanup: false };
      }
      return {
        state: {
          ...state,
          outputTranscript: event.text,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "MANUAL_STOP":
      return {
        state: {
          ...state,
          connectionState: "offline",
          voiceState: "idle",
          error: null,
          wasReady: false,
          reconnectAttempts: 0,
          suppressAudioUntilAck: false,
        },
        shouldReconnect: false,
        shouldCleanup: true,
      };

    case "SERVER_ERROR":
      return {
        state: {
          ...state,
          connectionState: "error",
          voiceState: "idle",
          error: event.message,
          suppressAudioUntilAck: false,
        },
        shouldReconnect: false,
        shouldCleanup: false,
      };

    case "WS_CLOSED":
      if (event.manualStop) {
        return {
          state: {
            ...state,
            connectionState: "offline",
            voiceState: "idle",
            wasReady: false,
            reconnectAttempts: 0,
            suppressAudioUntilAck: false,
          },
          shouldReconnect: false,
          shouldCleanup: true,
        };
      }
      if (state.connectionState === "error") {
        return {
          state: {
            ...state,
            voiceState: "idle",
            suppressAudioUntilAck: false,
          },
          shouldReconnect: false,
          shouldCleanup: true,
        };
      }
      if (
        state.wasReady &&
        !event.clean &&
        state.reconnectAttempts < MAX_RECONNECT_ATTEMPTS
      ) {
        return {
          state: {
            ...state,
            connectionState: "reconnecting",
            voiceState: "idle",
            reconnectAttempts: state.reconnectAttempts + 1,
            suppressAudioUntilAck: false,
          },
          shouldReconnect: true,
          shouldCleanup: false,
        };
      }
      if (state.wasReady && event.clean) {
        return {
          state: {
            ...state,
            connectionState: "offline",
            voiceState: "idle",
            wasReady: false,
            reconnectAttempts: 0,
            suppressAudioUntilAck: false,
          },
          shouldReconnect: false,
          shouldCleanup: true,
        };
      }
      return {
        state: {
          ...state,
          connectionState: "error",
          voiceState: "idle",
          error:
            state.error ??
            (state.wasReady
              ? "Voice connection lost. Click Retry voice to reconnect."
              : "Voice connection failed before the session became ready."),
          wasReady: false,
          suppressAudioUntilAck: false,
        },
        shouldReconnect: false,
        shouldCleanup: true,
      };
  }
}

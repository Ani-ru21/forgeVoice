import { useCallback, useEffect, useRef, useState } from "react";
import { API_BASE_URL } from "../services/apiClient";
import {
  ACKNOWLEDGEMENT_FALLBACKS,
  createInitialLiveVoiceState,
  deriveLiveVoiceStatus,
  LiveConnectionState,
  LiveVoiceEvent,
  LiveVoiceMachineState,
  LiveVoiceStatus,
  reduceLiveVoiceEvent,
} from "./liveVoiceState";

export type { LiveConnectionState, LiveVoiceStatus };

const ACK_FALLBACK_DELAY_MS = 1400;
const RECONNECT_DELAY_MS = 600;

function websocketUrl(): string {
  return `${API_BASE_URL.replace(/^http/, "ws")}/api/v1/voice/ws`;
}

export function useLiveVoiceSession() {
  const [machine, setMachine] = useState<LiveVoiceMachineState>(
    createInitialLiveVoiceState
  );
  const machineRef = useRef<LiveVoiceMachineState>(machine);

  const socketRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const inputContextRef = useRef<AudioContext | null>(null);
  const outputContextRef = useRef<AudioContext | null>(null);
  const captureNodeRef = useRef<AudioWorkletNode | null>(null);
  const playbackNodeRef = useRef<AudioWorkletNode | null>(null);
  const manualStopRef = useRef(false);
  const ackFallbackTimerRef = useRef<number | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);

  const cancelAckFallback = useCallback(() => {
    if (ackFallbackTimerRef.current !== null) {
      window.clearTimeout(ackFallbackTimerRef.current);
      ackFallbackTimerRef.current = null;
    }
  }, []);

  const cancelReconnectTimer = useCallback(() => {
    if (reconnectTimerRef.current !== null) {
      window.clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
  }, []);

  const clearPlayback = useCallback(() => {
    playbackNodeRef.current?.port.postMessage({ type: "clear" });
  }, []);

  const dispatch = useCallback((event: LiveVoiceEvent) => {
    const result = reduceLiveVoiceEvent(machineRef.current, event);
    machineRef.current = result.state;
    setMachine(result.state);
    return result;
  }, []);

  const scheduleAckFallback = useCallback(
    (interruptionIndex: number) => {
      cancelAckFallback();
      ackFallbackTimerRef.current = window.setTimeout(() => {
        ackFallbackTimerRef.current = null;
        if (socketRef.current?.readyState !== WebSocket.OPEN) {
          return;
        }
        const phrase =
          ACKNOWLEDGEMENT_FALLBACKS[
            Math.max(0, interruptionIndex - 1) % ACKNOWLEDGEMENT_FALLBACKS.length
          ];
        dispatch({ type: "INTERRUPTION_ACK_FALLBACK", text: phrase });
      }, ACK_FALLBACK_DELAY_MS);
    },
    [cancelAckFallback, dispatch]
  );

  const cleanupAudioAndSocket = useCallback(async () => {
    cancelAckFallback();
    cancelReconnectTimer();
    const socket = socketRef.current;
    socketRef.current = null;
    if (socket && socket.readyState !== WebSocket.CLOSED) {
      socket.onclose = null;
      socket.onerror = null;
      socket.onmessage = null;
      socket.close();
    }
    if (captureNodeRef.current) {
      captureNodeRef.current.port.onmessage = null;
      captureNodeRef.current.disconnect();
      captureNodeRef.current = null;
    }
    if (playbackNodeRef.current) {
      playbackNodeRef.current.port.postMessage({ type: "clear" });
      playbackNodeRef.current.disconnect();
      playbackNodeRef.current = null;
    }
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    await inputContextRef.current?.close();
    inputContextRef.current = null;
    await outputContextRef.current?.close();
    outputContextRef.current = null;
  }, [cancelAckFallback, cancelReconnectTimer]);

  const openWebSocket = useCallback(() => {
    const socket = new WebSocket(websocketUrl());
    socket.binaryType = "arraybuffer";
    socketRef.current = socket;

    if (captureNodeRef.current) {
      captureNodeRef.current.port.onmessage = (event: MessageEvent<ArrayBuffer>) => {
        if (socketRef.current === socket && socket.readyState === WebSocket.OPEN) {
          socket.send(event.data);
        }
      };
    }

    socket.onopen = () => {
      if (socketRef.current !== socket) return;
      socket.send(JSON.stringify({ type: "start", language_hint: "en" }));
      dispatch({ type: "WS_OPEN" });
    };

    socket.onmessage = async (event) => {
      if (socketRef.current !== socket) return;
      if (typeof event.data !== "string") {
        const pcm =
          event.data instanceof ArrayBuffer
            ? event.data
            : await event.data.arrayBuffer();
        if (machineRef.current.suppressAudioUntilAck) {
          return;
        }
        cancelAckFallback();
        playbackNodeRef.current?.port.postMessage(pcm, [pcm]);
        dispatch({ type: "AUDIO_CHUNK_RECEIVED" });
        return;
      }

      let message: { type: string; message?: string; text?: string };
      try {
        message = JSON.parse(event.data) as typeof message;
      } catch {
        dispatch({
          type: "SERVER_ERROR",
          message: "Received an invalid voice response from the backend.",
        });
        return;
      }

      if (message.type === "ready") {
        dispatch({ type: "SERVER_READY" });
      } else if (message.type === "interrupt_acknowledged") {
        clearPlayback();
        dispatch({ type: "SERVER_INTERRUPT_ACKNOWLEDGED" });
      } else if (message.type === "interrupted") {
        clearPlayback();
        const { state } = dispatch({ type: "SERVER_INTERRUPTED" });
        scheduleAckFallback(state.interruptionCount);
      } else if (message.type === "turn_complete") {
        dispatch({ type: "SERVER_TURN_COMPLETE" });
      } else if (message.type === "input_transcript") {
        cancelAckFallback();
        dispatch({ type: "SERVER_INPUT_TRANSCRIPT", text: message.text || "" });
      } else if (message.type === "output_transcript") {
        if (!machineRef.current.suppressAudioUntilAck) {
          cancelAckFallback();
        }
        dispatch({ type: "SERVER_OUTPUT_TRANSCRIPT", text: message.text || "" });
      } else if (message.type === "error") {
        dispatch({
          type: "SERVER_ERROR",
          message: message.message || "Voice session error.",
        });
      }
    };

    socket.onerror = () => {
      if (socketRef.current !== socket) return;
      if (machineRef.current.connectionState !== "reconnecting") {
        dispatch({
          type: "SERVER_ERROR",
          message:
            "Voice connection failed. Check the backend and Live API configuration.",
        });
      }
    };

    socket.onclose = (closeEvent) => {
      if (socketRef.current !== socket) return;
      socketRef.current = null;
      const result = dispatch({
        type: "WS_CLOSED",
        manualStop: manualStopRef.current,
        clean: closeEvent.code === 1000,
      });
      if (result.shouldReconnect) {
        cancelReconnectTimer();
        reconnectTimerRef.current = window.setTimeout(() => {
          reconnectTimerRef.current = null;
          if (!manualStopRef.current && streamRef.current) {
            openWebSocket();
          }
        }, RECONNECT_DELAY_MS);
        return;
      }
      if (result.shouldCleanup) {
        void cleanupAudioAndSocket();
      }
    };
  }, [
    cancelAckFallback,
    cancelReconnectTimer,
    cleanupAudioAndSocket,
    clearPlayback,
    dispatch,
    scheduleAckFallback,
  ]);

  const stop = useCallback(async () => {
    manualStopRef.current = true;
    try {
      if (socketRef.current?.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify({ type: "audio_end" }));
      }
    } finally {
      await cleanupAudioAndSocket();
      dispatch({ type: "MANUAL_STOP" });
    }
  }, [cleanupAudioAndSocket, dispatch]);

  const start = useCallback(async () => {
    const current = machineRef.current.connectionState;
    if (
      current === "connecting" ||
      current === "connected" ||
      current === "reconnecting"
    ) {
      return;
    }
    manualStopRef.current = false;
    await cleanupAudioAndSocket();
    dispatch({ type: "START_REQUESTED" });

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      streamRef.current = stream;

      const inputContext = new AudioContext();
      const outputContext = new AudioContext({ sampleRate: 24000 });
      inputContextRef.current = inputContext;
      outputContextRef.current = outputContext;

      if (outputContext.sampleRate !== 24000) {
        throw new Error(
          "This browser could not create a 24 kHz playback context."
        );
      }

      await inputContext.resume();
      await outputContext.resume();
      await inputContext.audioWorklet.addModule("/audio-capture-processor.js");
      await outputContext.audioWorklet.addModule("/audio-playback-processor.js");

      const playback = new AudioWorkletNode(
        outputContext,
        "forgevoice-playback"
      );
      playback.connect(outputContext.destination);
      playbackNodeRef.current = playback;

      const capture = new AudioWorkletNode(inputContext, "forgevoice-capture");
      captureNodeRef.current = capture;
      const source = inputContext.createMediaStreamSource(stream);
      source.connect(capture);

      openWebSocket();
    } catch (cause) {
      await cleanupAudioAndSocket();
      dispatch({
        type: "SERVER_ERROR",
        message:
          cause instanceof Error
            ? cause.message
            : "Microphone permission or voice setup failed.",
      });
    }
  }, [cleanupAudioAndSocket, dispatch, openWebSocket]);

  const interrupt = useCallback(() => {
    clearPlayback();
    const { state } = dispatch({ type: "USER_INTERRUPT" });
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      socketRef.current.send(JSON.stringify({ type: "interrupt" }));
    }
    scheduleAckFallback(state.interruptionCount);
  }, [clearPlayback, dispatch, scheduleAckFallback]);

  useEffect(() => {
    return () => {
      manualStopRef.current = true;
      void cleanupAudioAndSocket();
    };
  }, [cleanupAudioAndSocket]);

  const liveStatus: LiveVoiceStatus = deriveLiveVoiceStatus(
    machine.connectionState,
    machine.voiceState
  );

  return {
    connectionState: machine.connectionState,
    voiceState: machine.voiceState,
    liveStatus,
    error: machine.error,
    inputTranscript: machine.inputTranscript,
    outputTranscript: machine.outputTranscript,
    start,
    stop,
    interrupt,
  };
}

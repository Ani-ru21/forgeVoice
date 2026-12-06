import { useCallback, useEffect, useRef, useState } from "react";
import { API_BASE_URL } from "../services/apiClient";
import { VoiceState } from "../types/workspace";

export type LiveConnectionState = "idle" | "connecting" | "connected" | "error";

function websocketUrl(): string {
  return `${API_BASE_URL.replace(/^http/, "ws")}/api/v1/voice/ws`;
}

export function useLiveVoiceSession() {
  const [connectionState, setConnectionState] = useState<LiveConnectionState>("idle");
  const [voiceState, setVoiceState] = useState<VoiceState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [inputTranscript, setInputTranscript] = useState("");
  const [outputTranscript, setOutputTranscript] = useState("");
  const socketRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const inputContextRef = useRef<AudioContext | null>(null);
  const outputContextRef = useRef<AudioContext | null>(null);
  const captureNodeRef = useRef<AudioWorkletNode | null>(null);
  const playbackNodeRef = useRef<AudioWorkletNode | null>(null);

  const cleanup = useCallback(async () => {
    socketRef.current?.close(); socketRef.current = null;
    captureNodeRef.current?.disconnect(); captureNodeRef.current = null;
    playbackNodeRef.current?.port.postMessage({ type: "clear" }); playbackNodeRef.current?.disconnect(); playbackNodeRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop()); streamRef.current = null;
    await inputContextRef.current?.close(); inputContextRef.current = null;
    await outputContextRef.current?.close(); outputContextRef.current = null;
  }, []);

  const stop = useCallback(async () => {
    try { if (socketRef.current?.readyState === WebSocket.OPEN) socketRef.current.send(JSON.stringify({ type: "audio_end" })); }
    finally { await cleanup(); setConnectionState("idle"); setVoiceState("idle"); }
  }, [cleanup]);

  const start = useCallback(async () => {
    if (connectionState === "connecting" || connectionState === "connected") return;
    setError(null); setConnectionState("connecting"); setVoiceState("listening");
    setInputTranscript(""); setOutputTranscript("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      streamRef.current = stream;
      const inputContext = new AudioContext();
      const outputContext = new AudioContext({ sampleRate: 24000 });
      inputContextRef.current = inputContext; outputContextRef.current = outputContext;
      if (outputContext.sampleRate !== 24000) throw new Error("This browser could not create a 24 kHz playback context.");
      await inputContext.resume(); await outputContext.resume();
      await inputContext.audioWorklet.addModule("/audio-capture-processor.js");
      await outputContext.audioWorklet.addModule("/audio-playback-processor.js");
      const playback = new AudioWorkletNode(outputContext, "forgevoice-playback"); playback.connect(outputContext.destination); playbackNodeRef.current = playback;
      const capture = new AudioWorkletNode(inputContext, "forgevoice-capture"); captureNodeRef.current = capture;
      const source = inputContext.createMediaStreamSource(stream); source.connect(capture);
      const socket = new WebSocket(websocketUrl()); socket.binaryType = "arraybuffer"; socketRef.current = socket;
      capture.port.onmessage = (event: MessageEvent<ArrayBuffer>) => { if (socket.readyState === WebSocket.OPEN) socket.send(event.data); };
      socket.onopen = () => { socket.send(JSON.stringify({ type: "start", language_hint: "en" })); setConnectionState("connected"); setVoiceState("listening"); };
      socket.onmessage = async (event) => {
        if (typeof event.data !== "string") {
          const pcm = event.data instanceof ArrayBuffer ? event.data : await event.data.arrayBuffer();
          playback.port.postMessage(pcm, [pcm]); setVoiceState("speaking"); return;
        }
        let message: { type: string; message?: string; text?: string };
        try { message = JSON.parse(event.data) as typeof message; } catch { setError("Received an invalid voice response from the backend."); setConnectionState("error"); return; }
        if (message.type === "interrupted") { playback.port.postMessage({ type: "clear" }); setVoiceState("listening"); }
        else if (message.type === "turn_complete") setVoiceState("listening");
        else if (message.type === "input_transcript") { setInputTranscript(message.text || ""); setVoiceState("processing"); }
        else if (message.type === "output_transcript") setOutputTranscript(message.text || "");
        else if (message.type === "error") { setError(message.message || "Voice session error."); setConnectionState("error"); }
      };
      socket.onerror = () => { setError("Voice connection failed. Check the backend and Live API configuration."); setConnectionState("error"); };
      socket.onclose = () => { socketRef.current = null; setConnectionState("idle"); setVoiceState("idle"); void cleanup(); };
    } catch (cause) {
      await cleanup(); setConnectionState("error"); setVoiceState("idle"); setError(cause instanceof Error ? cause.message : "Microphone permission or voice setup failed.");
    }
  }, [cleanup, connectionState]);

  const interrupt = useCallback(() => {
    playbackNodeRef.current?.port.postMessage({ type: "clear" });
    if (socketRef.current?.readyState === WebSocket.OPEN) socketRef.current.send(JSON.stringify({ type: "interrupt" }));
    setVoiceState("listening");
  }, []);

  useEffect(() => () => { void cleanup(); }, [cleanup]);
  return { connectionState, voiceState, error, inputTranscript, outputTranscript, start, stop, interrupt };
}

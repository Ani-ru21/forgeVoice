import { LiveConnectionState } from "../hooks/useLiveVoiceSession";
import { VoiceState } from "../types/workspace";
import "../styles/voice.css";

interface MicControlProps { connectionState: LiveConnectionState; voiceState: VoiceState; error: string | null; onStart: () => void; onStop: () => void; onInterrupt: () => void; }

const LABELS: Record<LiveConnectionState, string> = { idle: "Start voice", connecting: "Connecting…", connected: "Stop voice", error: "Retry voice" };

export function MicControl({ connectionState, voiceState, error, onStart, onStop, onInterrupt }: MicControlProps) {
  const active = connectionState === "connected";
  return <section className="mic-control" aria-label="Native voice control"><div className="mic-control__main"><button type="button" className={`mic-button mic-button--${voiceState}`} onClick={active ? onStop : onStart} disabled={connectionState === "connecting"} aria-label={LABELS[connectionState]}><span className="mic-button__ring" aria-hidden="true" />{LABELS[connectionState]}</button><div className="mic-control__info"><div className="mic-control__headline"><strong>Native voice</strong><span className={`badge ${active ? "badge--ok" : connectionState === "error" ? "badge--danger" : "badge--subtle"}`}>{connectionState === "connected" ? voiceState : connectionState}</span></div><p className="mic-control__helper">16 kHz microphone PCM → Gemini Live → 24 kHz native audio. Browser microphone access is requested only when started.</p>{active && voiceState === "speaking" && <button type="button" className="btn btn--warning btn--sm" onClick={onInterrupt}>Interrupt response</button>}{error && <p className="mic-error" role="alert">{error}</p>}</div></div></section>;
}

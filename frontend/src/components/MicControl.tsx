import { LiveConnectionState, LiveVoiceStatus } from "../hooks/useLiveVoiceSession";
import { VoiceState } from "../types/workspace";
import "../styles/voice.css";

interface MicControlProps {
  connectionState: LiveConnectionState;
  voiceState: VoiceState;
  liveStatus: LiveVoiceStatus;
  error: string | null;
  onStart: () => void;
  onStop: () => void;
  onInterrupt: () => void;
}

const BUTTON_LABELS: Record<LiveConnectionState, string> = {
  offline: "Start voice",
  connecting: "Connecting…",
  connected: "Stop voice",
  reconnecting: "Reconnecting…",
  error: "Retry voice",
};

const STATUS_LABELS: Record<LiveVoiceStatus, string> = {
  offline: "Offline",
  connecting: "Connecting",
  listening: "Listening",
  processing: "Processing",
  speaking: "Speaking",
  reconnecting: "Reconnecting",
  error: "Error",
};

const STATUS_BADGE_CLASS: Record<LiveVoiceStatus, string> = {
  offline: "badge--subtle",
  connecting: "badge--warn",
  listening: "badge--ok",
  processing: "badge--lang",
  speaking: "badge--lang",
  reconnecting: "badge--warn",
  error: "badge--danger",
};

export function MicControl({
  connectionState,
  voiceState,
  liveStatus,
  error,
  onStart,
  onStop,
  onInterrupt,
}: MicControlProps) {
  const active = connectionState === "connected";
  const busyConnecting =
    connectionState === "connecting" || connectionState === "reconnecting";

  return (
    <section className="mic-control" aria-label="Native voice control">
      <div className="mic-control__main">
        <button
          type="button"
          className={`mic-button mic-button--${liveStatus}`}
          onClick={active ? onStop : onStart}
          disabled={busyConnecting}
          aria-label={BUTTON_LABELS[connectionState]}
        >
          <span className="mic-button__ring" aria-hidden="true" />
          {BUTTON_LABELS[connectionState]}
        </button>

        <div className="mic-control__info">
          <div className="mic-control__headline">
            <strong>Native voice</strong>
            <span className={`badge ${STATUS_BADGE_CLASS[liveStatus]}`}>
              {STATUS_LABELS[liveStatus]}
            </span>
          </div>
          <p className="mic-control__helper">
            16 kHz microphone PCM → Gemini Live → 24 kHz native audio. Browser
            microphone access is requested only when started.
          </p>
          {active && voiceState === "speaking" && (
            <button
              type="button"
              className="btn btn--warning btn--sm"
              onClick={onInterrupt}
            >
              Interrupt response
            </button>
          )}
          {error && (
            <p className="mic-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
    </section>
  );
}

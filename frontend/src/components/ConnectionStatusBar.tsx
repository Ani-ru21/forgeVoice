import { LiveVoiceStatus } from "../hooks/useLiveVoiceSession";
import {
  BackendConnectionState,
  HealthResponse,
  VoiceState,
} from "../types/workspace";

interface ConnectionStatusBarProps {
  backendStatus: BackendConnectionState;
  healthInfo: HealthResponse | null;
  voiceState: VoiceState;
  liveVoiceStatus: LiveVoiceStatus;
  onRefreshHealth: () => void;
}

const BACKEND_LABEL: Record<BackendConnectionState, string> = {
  checking: "Checking Backend...",
  connected: "Backend connected",
  degraded: "Backend connected · degraded",
  offline: "Backend unavailable",
};

const LIVE_PILL_CLASS: Record<LiveVoiceStatus, string> = {
  offline: "pill--subtle",
  connecting: "pill--degraded",
  reconnecting: "pill--degraded",
  listening: "pill--connected",
  processing: "pill--connected",
  speaking: "pill--connected",
  error: "pill--offline",
};

export function ConnectionStatusBar({
  backendStatus,
  healthInfo,
  voiceState,
  liveVoiceStatus,
  onRefreshHealth,
}: ConnectionStatusBarProps) {
  return (
    <header className="status-bar">
      <div className="status-bar__brand">
        <span className="brand-mark" aria-hidden="true">
          FV
        </span>
        <div>
          <h1 className="brand-title">ForgeVoice</h1>
          <p className="brand-subtitle">
            Voice-First Engineering Knowledge &amp; Decision Assistant
          </p>
        </div>
      </div>

      <div className="status-bar__indicators">
        <span className={`pill pill--${backendStatus}`}>
          <span className="status-dot" aria-hidden="true" />
          {BACKEND_LABEL[backendStatus]}
          {healthInfo ? ` · v${healthInfo.version}` : ""}
        </span>

        <span className={`pill ${LIVE_PILL_CLASS[liveVoiceStatus]}`}>
          Voice: <strong>{liveVoiceStatus.toUpperCase()}</strong>
        </span>

        <span className={`pill pill--voice-${voiceState}`}>
          Text pipeline: <strong>{voiceState === "processing" ? "PROCESSING" : "READY"}</strong>
        </span>

        <button
          type="button"
          className="btn btn--ghost btn--sm"
          onClick={onRefreshHealth}
        >
          Check Health
        </button>
      </div>
    </header>
  );
}

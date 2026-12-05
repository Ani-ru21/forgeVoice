import {
  BackendConnectionState,
  HealthResponse,
  VoiceState,
} from "../types/workspace";

interface ConnectionStatusBarProps {
  backendStatus: BackendConnectionState;
  healthInfo: HealthResponse | null;
  voiceState: VoiceState;
  onRefreshHealth: () => void;
}

const BACKEND_LABEL: Record<BackendConnectionState, string> = {
  checking: "Checking Backend...",
  connected_stub: "FastAPI Connected (Stub Mode)",
  offline: "Backend Offline (Mock UI Only)",
};

export function ConnectionStatusBar({
  backendStatus,
  healthInfo,
  voiceState,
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
        <span className="pill pill--mock" title="External AI and ticket APIs are not connected yet">
          Mock UI &amp; Synthetic Data
        </span>

        <span className={`pill pill--${backendStatus}`}>
          <span className="status-dot" aria-hidden="true" />
          {BACKEND_LABEL[backendStatus]}
          {healthInfo ? ` · v${healthInfo.version}` : ""}
        </span>

        <span className={`pill pill--voice-${voiceState}`}>
          Voice State: <strong>{voiceState.toUpperCase()}</strong>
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

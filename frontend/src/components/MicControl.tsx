import { VoiceState } from "../types/workspace";

interface MicControlProps {
  voiceState: VoiceState;
  onSelectState: (state: VoiceState) => void;
  onCycleState: () => void;
  onSimulateBargeIn: () => void;
}

const STATE_DETAILS: Record<
  VoiceState,
  { label: string; helper: string }
> = {
  idle: {
    label: "Idle",
    helper: "Ready for voice or text query (simulated UI state)",
  },
  listening: {
    label: "Listening",
    helper: "Simulated VAD active — awaiting EN / EN-HI / EN-KN audio",
  },
  processing: {
    label: "Processing",
    helper: "Simulated retrieval & conflict check in progress",
  },
  speaking: {
    label: "Speaking",
    helper: "Simulated audio playback — barge-in interrupt enabled",
  },
};

const VOICE_STATES: VoiceState[] = [
  "idle",
  "listening",
  "processing",
  "speaking",
];

export function MicControl({
  voiceState,
  onSelectState,
  onCycleState,
  onSimulateBargeIn,
}: MicControlProps) {
  const active = STATE_DETAILS[voiceState];

  return (
    <section className="mic-control" aria-label="Simulated Microphone Control">
      <div className="mic-control__main">
        <button
          type="button"
          className={`mic-button mic-button--${voiceState}`}
          onClick={onCycleState}
          aria-label={`Microphone state ${active.label}. Click to cycle simulated states.`}
        >
          <span className="mic-button__ring" aria-hidden="true" />
          <span className="mic-button__label">{active.label}</span>
        </button>

        <div className="mic-control__info">
          <div className="mic-control__headline">
            <strong>Microphone Control</strong>
            <span className="badge badge--subtle">Simulated (No Live Audio)</span>
          </div>
          <p className="mic-control__helper">{active.helper}</p>

          <div className="mic-control__state-pills" role="group" aria-label="Voice state selector">
            {VOICE_STATES.map((state) => (
              <button
                key={state}
                type="button"
                className={`state-chip ${
                  voiceState === state ? "state-chip--active" : ""
                }`}
                onClick={() => onSelectState(state)}
              >
                {STATE_DETAILS[state].label}
              </button>
            ))}

            {voiceState === "speaking" && (
              <button
                type="button"
                className="btn btn--warning btn--sm"
                onClick={onSimulateBargeIn}
              >
                Simulate Barge-In
              </button>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}

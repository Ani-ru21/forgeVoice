import { FormEvent, useState } from "react";
import { SAMPLE_PROMPTS } from "../services/mockWorkspaceData";
import { ChatMessage, VoiceState } from "../types/workspace";
import { MessageList } from "./MessageList";
import { MicControl } from "./MicControl";

interface ConversationPanelProps {
  messages: ChatMessage[];
  voiceState: VoiceState;
  selectedCitationId: string | null;
  onSelectCitation: (citationId: string) => void;
  onSelectVoiceState: (state: VoiceState) => void;
  onCycleVoiceState: () => void;
  onSimulateBargeIn: () => void;
  onSubmitMockQuery: (
    content: string,
    languageHint: "en" | "en-hi" | "en-kn"
  ) => void;
}

export function ConversationPanel({
  messages,
  voiceState,
  selectedCitationId,
  onSelectCitation,
  onSelectVoiceState,
  onCycleVoiceState,
  onSimulateBargeIn,
  onSubmitMockQuery,
}: ConversationPanelProps) {
  const [draft, setDraft] = useState("");
  const [languageHint, setLanguageHint] = useState<"en" | "en-hi" | "en-kn">(
    "en"
  );

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!draft.trim()) {
      return;
    }
    onSubmitMockQuery(draft, languageHint);
    setDraft("");
  };

  return (
    <section className="panel panel--conversation" aria-label="Engineering Conversation">
      <div className="panel__header">
        <div>
          <h2 className="panel__title">Engineering Conversation</h2>
          <p className="panel__caption">
            Simulated conversation stream with EN / EN-HI / EN-KN code-switch samples
          </p>
        </div>
        <span className="badge badge--subtle">{messages.length} turns</span>
      </div>

      <MicControl
        voiceState={voiceState}
        onSelectState={onSelectVoiceState}
        onCycleState={onCycleVoiceState}
        onSimulateBargeIn={onSimulateBargeIn}
      />

      <MessageList
        messages={messages}
        selectedCitationId={selectedCitationId}
        onSelectCitation={onSelectCitation}
      />

      <div className="composer-area">
        <div className="sample-prompts" aria-label="Sample mock prompts">
          {SAMPLE_PROMPTS.map((sample) => (
            <button
              key={sample.label}
              type="button"
              className="btn btn--ghost btn--xs"
              onClick={() => onSubmitMockQuery(sample.text, sample.languageHint)}
            >
              {sample.label}
            </button>
          ))}
        </div>

        <form className="composer-form" onSubmit={handleSubmit}>
          <select
            aria-label="Query language hint"
            className="composer-select"
            value={languageHint}
            onChange={(e) =>
              setLanguageHint(e.target.value as "en" | "en-hi" | "en-kn")
            }
          >
            <option value="en">EN</option>
            <option value="en-hi">EN-HI</option>
            <option value="en-kn">EN-KN</option>
          </select>

          <input
            type="text"
            className="composer-input"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Test a mock engineering query (no live AI call made)..."
          />

          <button type="submit" className="btn btn--primary">
            Send Mock Query
          </button>
        </form>
      </div>
    </section>
  );
}

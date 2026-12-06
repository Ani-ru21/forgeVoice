import { FormEvent, useState } from "react";
import { SAMPLE_PROMPTS } from "../services/mockWorkspaceData";
import { ChatMessage, VoiceState } from "../types/workspace";
import { MessageList } from "./MessageList";
import { MicControl } from "./MicControl";
import { LiveConnectionState, LiveVoiceStatus } from "../hooks/useLiveVoiceSession";
import "../styles/transcript.css";

interface Props { messages: ChatMessage[]; voiceState: VoiceState; liveVoiceState: VoiceState; liveStatus: LiveVoiceStatus; selectedCitationId: string | null; onSelectCitation: (id: string) => void; onSubmitQuery: (content: string, language: "en" | "en-hi" | "en-kn") => void; isLoading: boolean; error: string | null; onRetry: () => void; liveConnectionState: LiveConnectionState; liveError: string | null; inputTranscript: string; outputTranscript: string; onStartVoice: () => void; onStopVoice: () => void; onInterruptVoice: () => void; }

export function ConversationPanel({ messages, voiceState, liveVoiceState, liveStatus, selectedCitationId, onSelectCitation, onSubmitQuery, isLoading, error, onRetry, liveConnectionState, liveError, inputTranscript, outputTranscript, onStartVoice, onStopVoice, onInterruptVoice }: Props) {
  const [draft, setDraft] = useState("");
  const [language, setLanguage] = useState<"en" | "en-hi" | "en-kn">("en");
  const submit = (event: FormEvent) => { event.preventDefault(); if (!isLoading && draft.trim()) { onSubmitQuery(draft, language); setDraft(""); } };
  return <section className="conversation-view" aria-label="Engineering conversation">
    <header className="workspace-header"><div><p className="eyebrow">Workspace / Engineering assistant</p><h2>Ask ForgeVoice</h2><p className="subtle">Grounded answers from your indexed engineering knowledge.</p></div><span className={`mode-badge ${voiceState === "processing" ? "mode-badge--active" : ""}`}>{isLoading ? "Searching evidence" : "Text workspace"}</span></header>
    <MicControl connectionState={liveConnectionState} voiceState={liveVoiceState} liveStatus={liveStatus} error={liveError} onStart={onStartVoice} onStop={onStopVoice} onInterrupt={onInterruptVoice} />
    {(inputTranscript || outputTranscript) && <div className="voice-transcript" aria-live="polite"><div><strong>You</strong><span>{inputTranscript || "Listening…"}</span></div><div><strong>ForgeVoice</strong><span>{outputTranscript || "Thinking…"}</span></div></div>}
    {error && <div className="alert alert--error" role="alert"><span>{error}</span><button className="link-button" onClick={onRetry}>Retry</button></div>}
    <div className="conversation-surface">
      {messages.length === 0 ? <div className="empty-conversation"><div className="empty-icon">✦</div><h3>Start with an engineering question</h3><p>ForgeVoice will retrieve relevant sources, call Gemini when configured, and show its evidence beside the answer.</p></div> : <MessageList messages={messages} selectedCitationId={selectedCitationId} onSelectCitation={onSelectCitation} />}
      {isLoading && <div className="loading-row" role="status"><span className="spinner" />Retrieving and grounding your answer…</div>}
    </div>
    <div className="composer-area"><div className="sample-prompts">{SAMPLE_PROMPTS.map((sample) => <button key={sample.label} type="button" className="suggestion" onClick={() => onSubmitQuery(sample.text, sample.languageHint)} disabled={isLoading}>{sample.label}</button>)}</div><form className="composer-form" onSubmit={submit}><select aria-label="Query language" value={language} onChange={(event) => setLanguage(event.target.value as typeof language)}><option value="en">EN</option><option value="en-hi">EN-HI</option><option value="en-kn">EN-KN</option></select><textarea value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); submit(event); } }} placeholder="Ask about a build, runbook, failure, or issue…" rows={2} disabled={isLoading} /><button type="submit" className="btn btn--primary" disabled={isLoading || !draft.trim()}>{isLoading ? "Working…" : "Send"}</button></form><p className="composer-hint">Enter to send · Shift+Enter for a new line · Evidence stays server-side</p></div>
  </section>;
}

import { CitationsPanel } from "../components/CitationsPanel";
import { ConnectionStatusBar } from "../components/ConnectionStatusBar";
import { ConversationPanel } from "../components/ConversationPanel";
import { ProposedActionsPanel } from "../components/ProposedActionsPanel";
import { useForgeVoiceWorkspace } from "../hooks/useForgeVoiceWorkspace";
import { useLiveVoiceSession } from "../hooks/useLiveVoiceSession";

export function WorkspacePage() {
  const liveVoice = useLiveVoiceSession();
  const {
    voiceState,
    backendStatus,
    healthInfo,
    checkHealth,
    messages,
    allCitations,
    allConflicts,
    selectedCitationId,
    setSelectedCitationId,
    actions,
    submitQuery,
    reviewAction,
    error,
    lastQuery,
  } = useForgeVoiceWorkspace();

  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <div className="sidebar-brand"><span className="brand-mark">FV</span><div><strong>ForgeVoice</strong><span>Engineering intelligence</span></div></div>
        <button className="new-conversation" type="button" onClick={() => window.location.reload()}>＋ New conversation</button>
        <nav className="sidebar-nav" aria-label="Workspace navigation"><span className="sidebar-label">Workspace</span><a className="sidebar-link sidebar-link--active" href="#conversation">◈ Conversation</a><a className="sidebar-link" href="#evidence">▤ Knowledge base</a><a className="sidebar-link" href="#actions">✓ Actions &amp; approvals</a></nav>
        <div className="sidebar-footer"><span className="sidebar-label">Environment</span><span className="environment-note">Local prototype<br />FastAPI + semantic retrieval</span></div>
      </aside>
      <div className="workspace-shell">
      <ConnectionStatusBar
        backendStatus={backendStatus}
        healthInfo={healthInfo}
        voiceState={voiceState}
        liveVoiceStatus={liveVoice.liveStatus}
        onRefreshHealth={() => void checkHealth()}
      />

      <main className="workspace-grid" id="conversation">
        <ConversationPanel
          messages={messages}
          voiceState={voiceState}
          liveVoiceState={liveVoice.voiceState}
          liveStatus={liveVoice.liveStatus}
          selectedCitationId={selectedCitationId}
          onSelectCitation={setSelectedCitationId}
          onSubmitQuery={submitQuery}
          isLoading={voiceState === "processing"}
          error={error}
          onRetry={() => lastQuery && void submitQuery(lastQuery.content, lastQuery.languageHint)}
          liveConnectionState={liveVoice.connectionState}
          liveError={liveVoice.error}
          inputTranscript={liveVoice.inputTranscript}
          outputTranscript={liveVoice.outputTranscript}
          onStartVoice={() => void liveVoice.start()}
          onStopVoice={() => void liveVoice.stop()}
          onInterruptVoice={liveVoice.interrupt}
        />

        <div className="workspace-sidebar" id="evidence">
          <CitationsPanel
            citations={allCitations}
            conflicts={allConflicts}
            selectedCitationId={selectedCitationId}
            onSelectCitation={setSelectedCitationId}
          />

          <ProposedActionsPanel
            actions={actions}
            onReviewAction={reviewAction}
          />
        </div>
      </main>
      </div>
    </div>
  );
}

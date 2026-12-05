import { CitationsPanel } from "../components/CitationsPanel";
import { ConnectionStatusBar } from "../components/ConnectionStatusBar";
import { ConversationPanel } from "../components/ConversationPanel";
import { ProposedActionsPanel } from "../components/ProposedActionsPanel";
import { useForgeVoiceWorkspace } from "../hooks/useForgeVoiceWorkspace";

export function WorkspacePage() {
  const {
    voiceState,
    setVoiceState,
    cycleVoiceState,
    simulateBargeIn,
    backendStatus,
    healthInfo,
    checkHealth,
    messages,
    allCitations,
    allConflicts,
    selectedCitationId,
    setSelectedCitationId,
    actions,
    submitMockQuery,
    reviewAction,
  } = useForgeVoiceWorkspace();

  return (
    <div className="workspace-shell">
      <ConnectionStatusBar
        backendStatus={backendStatus}
        healthInfo={healthInfo}
        voiceState={voiceState}
        onRefreshHealth={() => void checkHealth()}
      />

      <main className="workspace-grid">
        <ConversationPanel
          messages={messages}
          voiceState={voiceState}
          selectedCitationId={selectedCitationId}
          onSelectCitation={setSelectedCitationId}
          onSelectVoiceState={setVoiceState}
          onCycleVoiceState={cycleVoiceState}
          onSimulateBargeIn={simulateBargeIn}
          onSubmitMockQuery={submitMockQuery}
        />

        <div className="workspace-sidebar">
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
  );
}

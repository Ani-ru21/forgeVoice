import { useCallback, useEffect, useMemo, useState } from "react";
import { decideAction, fetchBackendHealth, fetchProposedActions, queryKnowledge } from "../services/apiClient";
import { ChatMessage, Citation, ConflictNotice, HealthResponse, ProposedAction, VoiceState } from "../types/workspace";

function now(): string { return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); }

export function useForgeVoiceWorkspace() {
  const [voiceState, setVoiceState] = useState<VoiceState>("idle");
  const [backendStatus, setBackendStatus] = useState<"checking" | "connected" | "degraded" | "offline">("checking");
  const [healthInfo, setHealthInfo] = useState<HealthResponse | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [actions, setActions] = useState<ProposedAction[]>([]);
  const [selectedCitationId, setSelectedCitationId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastQuery, setLastQuery] = useState<{ content: string; languageHint: "en" | "en-hi" | "en-kn" } | null>(null);

  const checkHealth = useCallback(async () => {
    setBackendStatus("checking");
    try {
      const health = await fetchBackendHealth();
      if (!health) throw new Error("Health endpoint returned no data");
      setHealthInfo(health);
      setBackendStatus(health.subsystems.some((item) => item.mode === "unconfigured") ? "degraded" : "connected");
    } catch { setHealthInfo(null); setBackendStatus("offline"); }
  }, []);
  const loadActions = useCallback(async () => { try { setActions(await fetchProposedActions()); } catch { /* query/status surfaces connectivity */ } }, []);
  useEffect(() => { void checkHealth(); void loadActions(); }, [checkHealth, loadActions]);

  const submitQuery = useCallback(async (content: string, languageHint: "en" | "en-hi" | "en-kn" = "en") => {
    const trimmed = content.trim(); if (!trimmed) return;
    setError(null); setLastQuery({ content: trimmed, languageHint }); setVoiceState("processing");
    setMessages((previous) => [...previous, { messageId: `user-${Date.now()}`, role: "user", content: trimmed, languageHint, timestamp: now(), citations: [], conflicts: [] }]);
    try {
      const result = await queryKnowledge(trimmed, languageHint);
      setMessages((previous) => [...previous, { messageId: `assistant-${Date.now()}`, role: "assistant", content: result.answer, timestamp: now(), citations: result.citations, conflicts: result.conflicts }]);
      setSelectedCitationId(result.citations[0]?.citationId ?? null); await loadActions();
    } catch (cause) { setError(cause instanceof Error ? cause.message : "The knowledge service could not answer this query."); }
    finally { setVoiceState("idle"); }
  }, [loadActions]);
  const reviewAction = useCallback(async (actionId: string, decision: "approved" | "rejected", note?: string) => {
    setError(null);
    try { await decideAction(actionId, decision === "approved" ? "approve" : "reject", "Workspace reviewer", note); await loadActions(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "The action decision failed."); }
  }, [loadActions]);
  const allCitations = useMemo(() => Array.from(new Map(messages.flatMap((message) => message.citations).map((item) => [item.citationId, item])).values()) as Citation[], [messages]);
  const allConflicts = useMemo(() => Array.from(new Map(messages.flatMap((message) => message.conflicts).map((item) => [item.conflictId, item])).values()) as ConflictNotice[], [messages]);
  return { voiceState, setVoiceState, backendStatus, healthInfo, checkHealth, messages, allCitations, allConflicts, selectedCitationId, setSelectedCitationId, actions, submitQuery, reviewAction, error, lastQuery };
}

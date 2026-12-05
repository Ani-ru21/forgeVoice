import { useCallback, useEffect, useMemo, useState } from "react";
import { fetchBackendHealth } from "../services/apiClient";
import {
  INITIAL_MOCK_ACTIONS,
  INITIAL_MOCK_MESSAGES,
  MOCK_CITATIONS,
  MOCK_CONFLICTS,
} from "../services/mockWorkspaceData";
import {
  BackendConnectionState,
  ChatMessage,
  Citation,
  ConflictNotice,
  HealthResponse,
  ProposedAction,
  VoiceState,
} from "../types/workspace";

function formatNowTime(): string {
  return new Date().toTimeString().slice(0, 8);
}

export function useForgeVoiceWorkspace() {
  const [voiceState, setVoiceState] = useState<VoiceState>("idle");
  const [backendStatus, setBackendStatus] =
    useState<BackendConnectionState>("checking");
  const [healthInfo, setHealthInfo] = useState<HealthResponse | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>(INITIAL_MOCK_MESSAGES);
  const [actions, setActions] = useState<ProposedAction[]>(INITIAL_MOCK_ACTIONS);
  const [selectedCitationId, setSelectedCitationId] = useState<string | null>(
    MOCK_CITATIONS[0]?.citationId ?? null
  );

  const checkHealth = useCallback(async () => {
    setBackendStatus("checking");
    const health = await fetchBackendHealth();
    if (health) {
      setHealthInfo(health);
      setBackendStatus("connected_stub");
    } else {
      setHealthInfo(null);
      setBackendStatus("offline");
    }
  }, []);

  useEffect(() => {
    void checkHealth();
  }, [checkHealth]);

  const allCitations = useMemo<Citation[]>(() => {
    const byId = new Map<string, Citation>();
    for (const msg of messages) {
      for (const citation of msg.citations) {
        byId.set(citation.citationId, citation);
      }
    }
    return Array.from(byId.values());
  }, [messages]);

  const allConflicts = useMemo<ConflictNotice[]>(() => {
    const byId = new Map<string, ConflictNotice>();
    for (const msg of messages) {
      for (const conflict of msg.conflicts) {
        byId.set(conflict.conflictId, conflict);
      }
    }
    return Array.from(byId.values());
  }, [messages]);

  const cycleVoiceState = useCallback(() => {
    const order: VoiceState[] = ["idle", "listening", "processing", "speaking"];
    setVoiceState((prev) => {
      const next = order[(order.indexOf(prev) + 1) % order.length];
      return next;
    });
  }, []);

  const simulateBargeIn = useCallback(() => {
    setVoiceState("listening");
    setMessages((prev) => {
      const last = prev[prev.length - 1];
      if (!last || last.role !== "assistant" || last.wasInterrupted) {
        return prev;
      }
      return [
        ...prev.slice(0, -1),
        { ...last, wasInterrupted: true },
      ];
    });
  }, []);

  const submitMockQuery = useCallback(
    (content: string, languageHint: "en" | "en-hi" | "en-kn" = "en") => {
      const trimmed = content.trim();
      if (!trimmed) {
        return;
      }

      const lower = trimmed.toLowerCase();
      const matchesThermal =
        lower.includes("thermal") ||
        lower.includes("24v") ||
        lower.includes("fpga") ||
        lower.includes("rev-c");

      const citations = matchesThermal
        ? [MOCK_CITATIONS[0], MOCK_CITATIONS[1]]
        : [MOCK_CITATIONS[2]];
      const conflicts = matchesThermal ? [MOCK_CONFLICTS[0]] : [];

      const userMessage: ChatMessage = {
        messageId: `msg-user-${Date.now()}`,
        role: "user",
        content: trimmed,
        languageHint,
        timestamp: formatNowTime(),
        citations: [],
        conflicts: [],
      };

      const assistantMessage: ChatMessage = {
        messageId: `msg-asst-${Date.now() + 1}`,
        role: "assistant",
        languageHint: "en",
        content: matchesThermal
          ? "[Mock UI Reply] Based on synthetic Runbook SRC-RB-204 (v2.4), Rev-C FPGA boards require a 78°C hard cutoff and 150 ms 24V delay. Legacy Wiki SRC-WK-109 (85°C) is flagged as conflicting. Live Gemini API is not connected yet."
          : "[Mock UI Reply] Based on synthetic GitHub Issue #412 (SRC-GH-412), check jumper J4 120-ohm termination on Rack B for CAN CRC drops. Live Gemini API is not connected yet.",
        timestamp: formatNowTime(),
        citations,
        conflicts,
      };

      setVoiceState("processing");
      setMessages((prev) => [...prev, userMessage, assistantMessage]);
      if (citations[0]) {
        setSelectedCitationId(citations[0].citationId);
      }
      window.setTimeout(() => setVoiceState("idle"), 450);
    },
    []
  );

  const reviewAction = useCallback(
    (
      actionId: string,
      decision: "approved" | "rejected",
      reviewNote?: string
    ) => {
      setActions((prev) =>
        prev.map((action) => {
          if (
            action.actionId !== actionId ||
            action.status !== "pending_approval"
          ) {
            return action;
          }
          return {
            ...action,
            status: decision,
            reviewedBy: "Lead Engineer (Mock UI)",
            reviewedAt: new Date().toISOString(),
            reviewNote:
              reviewNote?.trim() ||
              (decision === "approved"
                ? "Approved in mock UI — external GitHub API not connected."
                : "Rejected in mock UI."),
          };
        })
      );
    },
    []
  );

  return {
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
  };
}

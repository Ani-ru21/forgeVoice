export type VoiceState = "idle" | "listening" | "processing" | "speaking";

export type BackendConnectionState = "checking" | "connected" | "degraded" | "offline";

export type SourceType =
  | "runbook"
  | "wiki"
  | "architecture_doc"
  | "github_issue"
  | "lab_note";

export interface Citation {
  citationId: string;
  sourceId: string;
  title: string;
  sourceType: SourceType;
  version: string;
  section: string;
  excerpt: string;
  relevanceScore: number;
  updatedAt: string;
  isOutdated: boolean;
}

export interface ConflictNotice {
  conflictId: string;
  topic: string;
  summary: string;
  conflictingSourceIds: string[];
  recommendedSourceId?: string;
  severity: "info" | "warning" | "high";
}

export interface ChatMessage {
  messageId: string;
  role: "user" | "assistant" | "system";
  content: string;
  languageHint?: "en" | "en-hi" | "en-kn";
  timestamp: string;
  citations: Citation[];
  conflicts: ConflictNotice[];
  wasInterrupted?: boolean;
}

export type ActionStatus =
  | "pending_approval"
  | "approved"
  | "rejected"
  | "executed";

export interface ProposedAction {
  actionId: string;
  actionType: "create_github_issue" | "update_runbook_note";
  title: string;
  description: string;
  targetRepository: string;
  labels: string[];
  sourceCitations: string[];
  evidence: string[];
  status: ActionStatus;
  requiresHumanApproval: true;
  createdAt: string;
  reviewedBy?: string;
  reviewedAt?: string;
  reviewNote?: string;
}

export interface KnowledgeSource {
  sourceId: string;
  title: string;
  sourceType: SourceType;
  version: string;
  updatedAt: string;
  author: string;
  url?: string;
  status: "active" | "deprecated" | "superseded";
  supersededBy?: string;
  summary: string;
}

export interface KnowledgeQueryResponse {
  query: string;
  answer: string;
  answerMode: "gemini" | "demo";
  isMock: boolean;
  context: Array<{
    chunkId: string;
    sourceId: string;
    section: string;
    text: string;
    semanticScore: number;
    keywordScore: number;
    relevanceScore: number;
  }>;
  citations: Citation[];
  sources: KnowledgeSource[];
  conflicts: ConflictNotice[];
}

export interface SubsystemHealth {
  name: string;
  mode: "mock" | "unconfigured" | "ready";
  detail: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  subsystems: SubsystemHealth[];
}

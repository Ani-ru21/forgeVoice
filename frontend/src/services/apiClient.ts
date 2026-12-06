import { ActionStatus, Citation, ConflictNotice, HealthResponse, KnowledgeQueryResponse, KnowledgeSource, ProposedAction } from "../types/workspace";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://127.0.0.1:8000";

export async function fetchBackendHealth(): Promise<HealthResponse | null> {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), 2500);

  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
      signal: controller.signal,
    });
    if (!response.ok) {
      return null;
    }
    return (await response.json()) as HealthResponse;
  } catch {
    return null;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) { super(message); }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    let message = `Backend request failed (${response.status})`;
    try { message = ((await response.json()) as { detail?: string }).detail || message; } catch { /* non-JSON error */ }
    throw new ApiError(response.status, message);
  }
  return (await response.json()) as T;
}

function mapCitation(item: Record<string, unknown>): Citation {
  return { citationId: String(item.citation_id), sourceId: String(item.source_id), title: String(item.title), sourceType: item.source_type as Citation["sourceType"], version: String(item.version), section: String(item.section), excerpt: String(item.excerpt), relevanceScore: Number(item.relevance_score), updatedAt: String(item.updated_at), isOutdated: Boolean(item.is_outdated) };
}
function mapConflict(item: Record<string, unknown>): ConflictNotice {
  return { conflictId: String(item.conflict_id), topic: String(item.topic), summary: String(item.summary), conflictingSourceIds: (item.conflicting_source_ids as string[]) || [], recommendedSourceId: item.recommended_source_id as string | undefined, severity: item.severity as ConflictNotice["severity"] };
}
function mapAction(item: Record<string, unknown>): ProposedAction {
  return { actionId: String(item.action_id), actionType: item.action_type as ProposedAction["actionType"], title: String(item.title), description: String(item.description), targetRepository: String(item.target_repository || "Not configured"), labels: (item.labels as string[]) || [], sourceCitations: (item.source_citations as string[]) || [], evidence: (item.evidence as string[]) || [], status: item.status as ActionStatus, requiresHumanApproval: true, createdAt: String(item.created_at), reviewedBy: item.reviewed_by as string | undefined, reviewedAt: item.reviewed_at as string | undefined, reviewNote: item.review_note as string | undefined };
}

export async function queryKnowledge(query: string, languageHint: string): Promise<KnowledgeQueryResponse> {
  const raw = await request<Record<string, unknown>>("/api/v1/knowledge/query", { method: "POST", body: JSON.stringify({ query, top_k: 5, include_deprecated: true, language_hint: languageHint }) });
  return {
    query: String(raw.query), answer: String(raw.answer), answerMode: raw.answer_mode as KnowledgeQueryResponse["answerMode"], isMock: Boolean(raw.is_mock),
    context: ((raw.context as Array<Record<string, unknown>>) || []).map((item) => ({ chunkId: String(item.chunk_id), sourceId: String(item.source_id), section: String(item.section), text: String(item.text), semanticScore: Number(item.semantic_score), keywordScore: Number(item.keyword_score), relevanceScore: Number(item.relevance_score) })),
    citations: ((raw.citations as Array<Record<string, unknown>>) || []).map(mapCitation),
    sources: ((raw.sources as Array<Record<string, unknown>>) || []).map((item) => ({ sourceId: String(item.source_id), title: String(item.title), sourceType: item.source_type as KnowledgeSource["sourceType"], version: String(item.version), updatedAt: String(item.updated_at), author: String(item.author), url: item.url as string | undefined, status: item.status as KnowledgeSource["status"], supersededBy: item.superseded_by as string | undefined, summary: String(item.summary) })),
    conflicts: ((raw.conflicts as Array<Record<string, unknown>>) || []).map(mapConflict),
  };
}

export async function fetchProposedActions(): Promise<ProposedAction[]> {
  const raw = await request<Array<Record<string, unknown>>>("/api/v1/actions/proposals");
  return raw.map(mapAction);
}

export async function decideAction(actionId: string, decision: "approve" | "reject", reviewer: string, note?: string): Promise<ProposedAction> {
  const raw = await request<{ action: Record<string, unknown> }>(`/api/v1/actions/${actionId}/${decision}`, { method: "POST", body: JSON.stringify({ reviewer, note: note?.trim() || undefined }) });
  return mapAction(raw.action);
}

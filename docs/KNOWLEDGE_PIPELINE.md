# ForgeVoice — Knowledge, Citations & Human-Approved Action Pipeline

> **Status**: Foundation phase serves synthetic in-memory sources and citations via `StubKnowledgeRetrievalService` and enforces human approval in `ActionApprovalService`.

## 1. Ingestion & Indexing (Planned)
1. **Connectors**:
   - Markdown/wiki runbooks and architecture docs (`docs/`, Confluence/Notion exports, or local lab repositories).
   - Live **GitHub Issues** (`backend/app/integrations/github_issues.py`) synced incrementally via issue number and `updated_at`.
2. **Metadata-Rich Chunking**:
   Each chunk stored in **PostgreSQL + pgvector** will carry:
   - `source_id`, `title`, `source_type`
   - `version` (e.g., `v2.4`), `updated_at`, `status` (`active`, `deprecated`, `superseded`), `superseded_by`
   - `section` heading and `embedding` vector (`text-embedding-004`).

## 2. Hybrid Retrieval & Version Awareness
- **Query Normalization**: When Gemini Live triggers a tool call (orchestrated via Google ADK), code-switched queries (`en-hi`, `en-kn`) are normalized into concise English technical search terms while retaining hardware identifiers (`Rev-C`, `SRC-RB-204`, `J4`).
- **Hybrid Ranking**: Combine pgvector cosine similarity with keyword/identifier matching and a recency/status boost so active runbooks outrank deprecated wikis.
- **Outdated Source Flagging**: Deprecated or superseded documents are not silently mixed with active truth — if retrieved for context, `Citation.is_outdated` is set to `true`.

## 3. Conflict Detection
When top-ranked chunks from different sources disagree on numeric thresholds, procedures, or hardware revisions (e.g., `85°C` in Legacy Wiki v1.1 vs `78°C` in Runbook v2.4):
1. A conflict-check step compares extracted claims/constraints across candidate chunks.
2. ForgeVoice emits a structured `ConflictNotice` naming `conflicting_source_ids` and `recommended_source_id`.
3. Both the spoken response and the frontend `CitationsPanel` highlight the contradiction explicitly instead of blending conflicting numbers.

## 4. Grounded Citations & Proposed Actions
- Every factual answer binds claims to `Citation` records (`source_id`, `version`, `section`, `excerpt`, `updated_at`).
- When ForgeVoice detects missing documentation, a stale wiki, or an engineering defect worth tracking, it creates a `ProposedAction` in state `pending_approval`.
- **Mandatory Human Gate**:
  - No background agent or voice utterance can bypass `ActionApprovalService.approve_action()`.
  - Only an explicit human click/request (`POST /api/v1/actions/{action_id}/approve`) transitions the draft to `approved` and dispatches `GitHubIssuesClient.create_issue()`.
  - Rejecting (`POST /api/v1/actions/{action_id}/reject`) closes the draft with audit metadata and zero external side effects.

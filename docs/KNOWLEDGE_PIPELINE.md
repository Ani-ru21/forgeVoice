# ForgeVoice — Knowledge, Citations & Human-Approved Action Pipeline

> **Status**: Phase 3 uses synthetic Markdown/plain-text documents, local sentence-transformer embeddings, an in-memory vector index, metadata-aware retrieval, citations, and potential conflict detection. PostgreSQL/pgvector remains planned.

## 1. Ingestion & Indexing (Phase 3 local prototype)
1. **Connectors**:
   - Markdown/wiki runbooks and architecture docs (`docs/`, Confluence/Notion exports, or local lab repositories).
   - Live **GitHub Issues** (`backend/app/integrations/github_issues.py`) synced incrementally via issue number and `updated_at`.
2. **Metadata-Rich Chunking**:
Each local vector chunk (later portable to **PostgreSQL + pgvector**) carries:
   - `source_id`, `title`, `source_type`
   - `version` (e.g., `v2.4`), `updated_at`, `status` (`active`, `deprecated`, `superseded`), `superseded_by`
   - `section` heading and a 384-dimensional `all-MiniLM-L6-v2` embedding.

The ingestion endpoint is `POST /api/v1/knowledge/documents`. Chunk size and
overlap are configurable through `KNOWLEDGE_CHUNK_SIZE` and
`KNOWLEDGE_CHUNK_OVERLAP`.

## 2. Hybrid Retrieval & Version Awareness
- **Semantic retrieval**: `SentenceTransformerEmbeddingProvider` creates genuine
  local sentence embeddings and ranks chunks by cosine similarity.
- **Hybrid ranking**: Token overlap is combined with semantic similarity to
  preserve exact identifiers such as `Rev-C`, `SRC-RB-204`, and `J4`.
- **Version awareness**: Deprecated/superseded chunks can be included for
  comparison, and citations expose status through `is_outdated`.
- **Outdated Source Flagging**: Deprecated or superseded documents are not silently mixed with active truth — if retrieved for context, `Citation.is_outdated` is set to `true`.

## 3. Conflict Detection
When top-ranked chunks from different sources disagree on numeric thresholds, procedures, or hardware revisions (e.g., `85°C` in Legacy Wiki v1.1 vs `78°C` in Runbook v2.4):
1. A deterministic conflict-check step compares overlapping candidate evidence and numeric claims.
2. ForgeVoice emits a structured `ConflictNotice` naming `conflicting_source_ids` and `recommended_source_id`.
3. Both the spoken response and the frontend `CitationsPanel` highlight the contradiction explicitly instead of blending conflicting numbers.

## 4. Grounded Citations & Proposed Actions
- Every factual answer binds claims to `Citation` records (`source_id`, `version`, `section`, `excerpt`, `updated_at`).
- `POST /api/v1/knowledge/query` returns answer context, source metadata,
  citations, and conflicts. It uses Gemini only when configured; otherwise it
  returns a clearly labelled demo response without inventing an answer.
- When ForgeVoice detects missing documentation, a stale wiki, or an engineering defect worth tracking, it creates a `ProposedAction` in state `pending_approval`.
- **Mandatory Human Gate**:
  - No background agent or voice utterance can bypass `ActionApprovalService.approve_action()`.
  - Only an explicit human click/request (`POST /api/v1/actions/{action_id}/approve`) transitions the draft to `approved` and dispatches `GitHubIssuesClient.create_issue()`.
  - Rejecting (`POST /api/v1/actions/{action_id}/reject`) closes the draft with audit metadata and zero external side effects.

## 5. Limitations

- The prototype vector store is process-local and is rebuilt from synthetic
  documents after restart.
- The embedding model is downloaded and cached locally on first use.
- Conflict detection identifies potential numeric disagreements; it does not
  prove which source is technically correct. An explicit `superseded_by`
  relationship is required before recommending a source.
- PostgreSQL/pgvector, ingestion connectors, reranking, and durable version
  history are later milestones.

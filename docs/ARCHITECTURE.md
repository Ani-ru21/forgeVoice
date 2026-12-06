# ForgeVoice — System Architecture

## High-Level Component Topology

```
+-----------------------------------------------------------------------+
|                       Frontend (React + TS + Vite)                    |
|  - ConnectionStatusBar      - ConversationPanel + MicControl          |
|  - CitationsPanel           - ProposedActionsPanel (Human Approval)   |
|  - Future: Web Audio API AudioWorklet (16 kHz PCM in / 24 kHz out)    |
+--------------------------+------------------------+-------------------+
                           | REST (/api/v1)         | WebSocket
                           v                        v (/api/v1/voice/ws)
+-----------------------------------------------------------------------+
|                       Backend (FastAPI + Pydantic)                    |
|  - API Layer: /health, /api/v1/chat, /knowledge, /actions             |
|  - Services:                                                          |
|      * GeminiTextService (text synthesis)                             |
|      * GeminiLiveAudioService (native audio session boundary)         |
|      * KnowledgeRetrievalService (local embeddings, RAG, conflicts)   |
|      * ActionApprovalService (human sign-off state machine)           |
|  - Integrations:                                                      |
|      * GitHubIssuesClient (read issues + approved draft submission)   |
|  - Planned Orchestration: Google ADK agent tools                      |
+--------------------------+------------------------+-------------------+
                           |                        |
                           v                        v
        +------------------------+     +---------------------------+
        | PostgreSQL + pgvector  |     | Google Gemini Live API &  |
        | (Embeddings, Versions, |     | GitHub Issues REST API    |
        |  Conflict Metadata)    |     | (Deferred from foundation)|
        +------------------------+     +---------------------------+
```

Phase 3 uses an in-memory local vector store populated from synthetic Markdown
and plain-text documents. `SentenceTransformerEmbeddingProvider` creates
384-dimensional `all-MiniLM-L6-v2` embeddings, while optional Gemini text
synthesis consumes only retrieved context. PostgreSQL/pgvector remains the
durable storage direction for a later phase.

Phase 4 adds `GitHubIssuesApiClient`, a server-side REST client for the
configured repository. Read-only issue listing/retrieval is exposed through
`/api/v1/github`. Creating an issue is only possible inside
`ActionApprovalService.approve_action()` after a pending action is explicitly
approved; the client also rejects drafts without an approval marker.

## Module Boundaries

### Backend (`backend/app/`)
- `main.py`: FastAPI factory, lifespan hooks, CORS, `X-Request-ID` middleware, and structured JSON logging. Voice startup does not require PostgreSQL or a vector database.
- `core/config.py`: `pydantic-settings` configuration reading `.env`, including local embedding and chunking settings.
- `core/exceptions.py`: Typed domain errors (`ResourceNotFoundError`, `ActionStateError`) mapped to uniform JSON error payloads.
- `models/`: Pydantic v2 schemas for health, chat turns, citations, conflict notices, and proposed actions.
- `services/`: Gemini text and native-audio Live services, `LocalVectorKnowledgeService`, pluggable embedding providers, deterministic knowledge stub, and `ActionApprovalService`.
- `api/v1/voice.py`: Per-browser WebSocket relay. It forwards raw PCM and Live interruption/turn events, suppresses stale interrupted-turn output, and never exposes the Gemini credential.
- `integrations/`: `GitHubIssuesClient` contract and `StubGitHubIssuesClient`.

### Frontend (`frontend/src/`)
- `types/workspace.ts`: TypeScript mirrors of the backend Pydantic contracts.
- `hooks/useForgeVoiceWorkspace.ts`: Backend-backed query, citation, error, health, and action approval state for the text workspace.
- `hooks/useLiveVoiceSession.ts` and `hooks/liveVoiceState.ts`: Browser audio lifecycle, bounded reconnect behavior, turn states, barge-in playback suppression, and cleanup.
- `services/apiClient.ts`: Typed browser client for knowledge queries, health, proposed actions, and explicit approval/rejection decisions. It never receives provider credentials.
- `components/`: Focused UI panels for conversation, microphone state control, source citations/conflicts, and human-approved action sign-off.

## Deployment Target
Cloud Run with an external database remains a future deployment direction. Production deployment, authentication, observability, durable transcripts, and WebSocket operational hardening are not implemented or verified.

# ForgeVoice — System Architecture

## High-Level Component Topology

```
+-----------------------------------------------------------------------+
|                       Frontend (React + TS + Vite)                    |
|  - ConnectionStatusBar      - ConversationPanel + MicControl          |
|  - CitationsPanel           - ProposedActionsPanel (Human Approval)   |
|  - Future: Web Audio API AudioWorklet (16 kHz PCM in / 24 kHz out)    |
+--------------------------+------------------------+-------------------+
                           | REST (/api/v1)         | Future: WebSocket
                           v                        v (/api/v1/voice/ws)
+-----------------------------------------------------------------------+
|                       Backend (FastAPI + Pydantic)                    |
|  - API Layer: /health, /api/v1/chat, /knowledge, /actions             |
|  - Services:                                                          |
|      * GeminiLiveService (audio session & tool-calling bridge)        |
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

## Module Boundaries

### Backend (`backend/app/`)
- `main.py`: FastAPI factory, lifespan hooks, CORS, `X-Request-ID` middleware, and structured JSON logging.
- `core/config.py`: `pydantic-settings` configuration reading `.env`, including local embedding and chunking settings.
- `core/exceptions.py`: Typed domain errors (`ResourceNotFoundError`, `ActionStateError`) mapped to uniform JSON error payloads.
- `models/`: Pydantic v2 schemas for health, chat turns, citations, conflict notices, and proposed actions.
- `services/`: Gemini text/stub services, `LocalVectorKnowledgeService`, pluggable embedding providers, deterministic knowledge stub, and `ActionApprovalService`.
- `integrations/`: `GitHubIssuesClient` contract and `StubGitHubIssuesClient`.

### Frontend (`frontend/src/`)
- `types/workspace.ts`: TypeScript mirrors of the backend Pydantic contracts.
- `hooks/useForgeVoiceWorkspace.ts`: Local workspace state, simulated voice state cycling, barge-in simulation, and backend `/health` polling.
- `components/`: Focused UI panels for conversation, microphone state control, source citations/conflicts, and human-approved action sign-off.

## Deployment Target
Both services are designed as stateless containers (with PostgreSQL + Cloud SQL/pgvector externalized) for **Google Cloud Run**, supporting WebSocket sticky sessions for Gemini Live streaming in production.

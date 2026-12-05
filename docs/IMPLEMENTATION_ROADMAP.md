# ForgeVoice — Implementation Roadmap

## Phase 1: Foundation (Current)
- [x] Modular FastAPI backend (`/health`, `/api/v1`, typed settings, structured JSON logging, domain error handlers)
- [x] Pydantic schemas for health, chat turns, citations, conflict notices, and proposed actions
- [x] Offline service/integration interfaces (`GeminiLiveService`, `KnowledgeRetrievalService`, `GitHubIssuesClient`, `ActionApprovalService`)
- [x] React + TypeScript + Vite frontend with mock conversation, 4-state mic UI, citations/conflicts panel, and human-approval queue
- [x] Architecture and pipeline documentation

## Phase 2: Knowledge Pipeline (PostgreSQL + pgvector)
- [ ] Add PostgreSQL + `pgvector` schema and migrations for documents, chunks, versions, and embeddings
- [ ] Implement synthetic lab corpus ingestion + Gemini embedding generation (`text-embedding-004`)
- [ ] Build hybrid vector + metadata retriever with version awareness and conflict detection

## Phase 3: Gemini Live Audio Streaming & Barge-In
- [ ] Add WebSocket endpoint `/api/v1/voice/ws` bridging browser AudioWorklet PCM frames to Gemini Live API
- [ ] Implement client AudioWorklet capture (16 kHz) and jitter-buffered playback (24 kHz)
- [ ] Wire mid-sentence barge-in flush, lab-noise VAD tuning, and EN / EN-HI / EN-KN prompt tuning

## Phase 4: ADK Tool Orchestration & Live GitHub Issues
- [ ] Integrate Google ADK tool calling for `search_knowledge`, `check_conflicts`, and `propose_github_issue`
- [ ] Implement authenticated `GitHubIssuesClient` (read repo issues + create issue strictly after human approval)
- [ ] Persist proposed action audit logs in PostgreSQL

## Phase 5: Hardening & Cloud Run Deployment
- [ ] Add containerfiles (`Dockerfile` for backend and frontend) and Cloud Run deployment config
- [ ] End-to-end demo verification with noisy-lab test audio and live GitHub sandbox repo

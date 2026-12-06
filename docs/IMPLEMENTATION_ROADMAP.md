# ForgeVoice — Implementation Roadmap

## Phase 1: Foundation (Complete)
- [x] Modular FastAPI backend (`/health`, `/api/v1`, typed settings, structured JSON logging, domain error handlers)
- [x] Pydantic schemas for health, chat turns, citations, conflict notices, and proposed actions
- [x] Offline service/integration interfaces (`GeminiLiveService`, `KnowledgeRetrievalService`, `GitHubIssuesClient`, `ActionApprovalService`)
- [x] React + TypeScript + Vite frontend with mock conversation, 4-state mic UI, citations/conflicts panel, and human-approval queue
- [x] Architecture and pipeline documentation

## Phase 2: Gemini Text Integration (Complete)
- [x] Add official `google-genai` text service with configurable model, timeout, and safe error handling
- [x] Preserve deterministic Gemini stub and add opt-in real integration test

## Phase 3: Local Knowledge Pipeline (Complete)
- [x] Ingest Markdown/plain text with source metadata, versions, timestamps, and status
- [x] Chunk documents with configurable size and overlap
- [x] Add pluggable local sentence-transformer embeddings and in-memory cosine vector retrieval
- [x] Add hybrid keyword matching, citations, source metadata, and potential conflict detection
- [x] Add deterministic demo answer when Gemini is unavailable
- [ ] Persist the index in PostgreSQL + `pgvector`
- [ ] Add durable connectors and incremental document version synchronization

## Phase 4: GitHub Issues Integration (Implemented, live creation unverified)
- [x] Add server-side GitHub REST client with configured repository and token
- [x] Add read-only list and individual issue endpoints
- [x] Gate issue creation behind explicit action approval
- [x] Add mocked API tests and safe provider error handling
- [ ] Verify against a dedicated test repository with a rotated least-privilege token

## Phase 5: Frontend Integration & Workspace UX (Complete)
- [x] Connect the React workspace to knowledge queries, citations, conflicts, health, and action approval APIs
- [x] Add responsive light enterprise workspace UI with loading, error, empty, and approval states
- [x] Keep provider credentials server-side and remove mock responses from the production conversation flow

## Phase 6A: Gemini Live Native Audio MVP (Implemented)
- [x] Add WebSocket endpoint `/api/v1/voice/ws` bridging browser AudioWorklet PCM frames to Gemini Live API
- [x] Implement client AudioWorklet capture (16 kHz) and bounded playback queue (24 kHz)
- [x] Keep one session across automatic VAD turns and repeated interruptions
- [x] Forward Live interruption events, suppress stale generations, and clear browser playback buffers
- [x] Preserve server-side credentials and add mocked WebSocket relay tests
- [x] Add frontend voice state machine tests for interruption and bounded reconnect recovery

## Phase 6B: Gemini Live hardening
- [ ] Add session resumption/watchdog recovery and durable voice turn metadata
- [ ] Add adaptive noise-floor calibration and push-to-talk fallback

## Phase 6: ADK Tool Orchestration & Live GitHub Issues
- [ ] Integrate Google ADK tool calling for `search_knowledge`, `check_conflicts`, and `propose_github_issue`
- [ ] Implement authenticated `GitHubIssuesClient` (read repo issues + create issue strictly after human approval)
- [ ] Persist proposed action audit logs in PostgreSQL

## Phase 7: Hardening & Cloud Run Deployment
- [ ] Add containerfiles (`Dockerfile` for backend and frontend) and Cloud Run deployment config
- [ ] End-to-end demo verification with noisy-lab test audio and live GitHub sandbox repo

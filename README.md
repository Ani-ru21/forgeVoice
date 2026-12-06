# ForgeVoice

**A voice-first engineering assistant powered by Gemini Live.**

ForgeVoice is a prototype for natural, multi-turn technical conversations. It is designed to feel like a helpful senior engineering colleague: an engineer can ask a question aloud, interrupt an answer, add context, and continue the conversation without restarting the voice session.

> **Release status (6 December 2026):** The Gemini Live browser voice flow, including manual interruption and conversational recovery, has been manually tested by the project author. Automated tests and a fresh-environment release run must still be executed before treating this as a fully verified release. The RAG/knowledge modules are present in the repository but are **not configured as part of the current voice demo**.

## What is implemented

### Gemini Live voice demo
- Browser microphone capture using `getUserMedia` and an `AudioWorklet`.
- Mono 16 kHz PCM audio streamed to the FastAPI backend over WebSocket.
- Backend-managed Gemini Live session; the Gemini API key stays server-side.
- Native 24 kHz PCM audio streamed back to browser playback.
- Multi-turn voice conversation over a persistent WebSocket session.
- Interruption handling that clears queued browser playback and suppresses stale output for the interrupted turn.
- Connection, listening, speaking, interruption, and error state handling in the frontend.
- English-focused system instructions that also ask Gemini Live to understand English–Hindi and English–Kannada code-switching. Robust multilingual/noisy-lab performance has not been formally benchmarked.

**Manual verification:** The author tested a browser conversation, interrupted Gemini while it was speaking, asked it to continue from the previous point, and interrupted again. That tested flow worked. This is a manual test, not a claim that every browser, network, device, or acoustic condition has been validated.

### Other code currently in the repository
- FastAPI health endpoint and versioned API router.
- Prototype knowledge/RAG modules for Markdown/plain-text ingestion, chunking, local sentence-transformer embeddings, in-memory similarity retrieval, citations, and potential conflict notices.
- GitHub Issues integration code with read endpoints and an explicit approval path for proposed issue creation.
- React + TypeScript + Vite workspace and UI components for knowledge results, citations, conflicts, and action proposals.
- Unit and integration test files for backend services, API routes, voice WebSocket behaviour, and frontend voice state.

The presence of these modules does **not** mean they are all connected to the current voice experience or ready for production use. See [Current limitations](#current-limitations).

## Current limitations — be accurate about the demo

- **RAG is not part of the verified voice flow.** The current Gemini Live voice session does not retrieve knowledge-base passages or speak RAG citations.
- **No persistent vector database is configured.** PostgreSQL/pgvector is not set up. The knowledge prototype uses an in-process index when its service is invoked; it is not durable across backend restarts.
- **Knowledge retrieval is not release-verified.** Treat the knowledge/RAG endpoints and related UI as experimental/unconfigured for this demo. Do not rely on them for the recorded submission.
- **GitHub issue creation is not verified against a live target repository for this release.** The code includes read endpoints and a human-approval gate, but live credentials, repository permissions, and issue creation must be configured and tested separately.
- **Voice transcripts and sessions are not durably stored.** The voice WebSocket session is scoped to the active browser connection; durable history/session resumption is not implemented.
- **No formal noisy-lab, latency, multilingual accuracy, or cross-browser benchmark has been completed.**
- **No production deployment, authentication/authorization layer, or production observability setup is provided.**
- Gemini Live model availability, API quota, and billing depend on the Google AI account and selected model.

## Architecture

```text
Browser
  Microphone
     |
     v
getUserMedia + AudioWorklet
  16 kHz mono PCM
     |
     v
WebSocket: /api/v1/voice/ws
     |
     v
FastAPI voice relay
     |
     v
Gemini Live API (server-side session)
     |
     v
24 kHz PCM audio
     |
     v
Browser AudioWorklet playback
```

The voice path is independent of PostgreSQL/pgvector and does not require the RAG service to be configured. The backend still needs a valid Gemini API key and a Live model available to the account.

## Quick start — Windows PowerShell

### 1. Prerequisites
- Python 3.11 or a compatible version supported by the pinned project dependencies.
- Node.js 18+ and npm.
- A Google Gemini API key with access to a Gemini Live model.

### 2. Configure the backend

From the repository root:

```powershell
cd backend
Copy-Item ..\.env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Edit `backend/.env` and set:

```env
USE_MOCK_SERVICES=false
GEMINI_API_KEY=your_real_gemini_api_key
GEMINI_LIVE_MODEL=your_available_gemini_live_model
```

Use a Live model enabled for your Google AI account. Model names and availability can change. Keep the real key only in `backend/.env`; never put it in frontend code or a `VITE_*` variable.

### 3. Start the backend

From the `backend` directory:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/health`. API documentation is available at `http://127.0.0.1:8000/docs`.

### 4. Start the frontend

Open a second PowerShell window:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173` and allow microphone access. The frontend expects the backend at `http://localhost:8000` by default.

**Important:** `USE_MOCK_SERVICES=false` selects the real Gemini service. If the API key is missing, invalid, out of quota, or the Live model is unavailable to the account, the voice session will fail. The RAG database is not required for this voice-only demo.

## Tests and verification

The repository includes backend pytest tests and frontend TypeScript/production-build checks. Run them locally before release:

Backend (from `backend`):

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Frontend (from `frontend`):

```powershell
npm.cmd run build
```

These automated tests do not by themselves verify a live Gemini Live session. A real voice smoke test requires a configured key/model and available API quota. A manual browser conversation and interruption test has been performed by the author; automated and fresh-environment results should be recorded separately.

## Repository structure

```text
forgeVoice/
├── backend/
│   ├── app/api/             # Health, chat, knowledge, GitHub and voice APIs
│   ├── app/core/            # Settings, errors and logging
│   ├── app/integrations/    # GitHub Issues client
│   ├── app/models/          # Pydantic schemas
│   ├── app/services/        # Gemini Live, knowledge and action services
│   └── tests/               # Backend tests
├── frontend/
│   ├── public/              # AudioWorklet processors
│   └── src/                 # React UI, hooks, API client and styles
├── docs/                    # Architecture and pipeline notes
├── .env.example             # Safe configuration template
└── .gitignore
```

## Future enhancements

1. **Complete the knowledge layer:** configure persistent PostgreSQL + pgvector, verify ingestion and semantic retrieval, and add durable source/version management.
2. **Connect voice to knowledge:** expose retrieval and conflict-checking tools to Gemini Live so spoken answers can use evidence and cite source/version metadata.
3. **Finish the ticket workflow:** verify GitHub read/write access against a dedicated sandbox repository and test the approval-to-issue-creation path end to end.
4. **Improve voice robustness:** add session resumption, reconnect/watchdog handling, durable turn metadata, and improved error diagnostics.
5. **Validate real-world audio:** test English/Hindi/Kannada code-switching, noisy environments, microphone/speaker combinations, and interruption latency.
6. **Harden for deployment:** add authentication, authorization, rate limits, secret management, observability, deployment configuration, and security testing.
7. **Expand automated coverage:** add reproducible browser end-to-end tests and an opt-in live Gemini smoke test in a controlled environment.

## Documentation

- [Project overview](docs/PROJECT_OVERVIEW.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Voice pipeline](docs/VOICE_PIPELINE.md)
- [Knowledge pipeline — experimental/unconfigured for the current demo](docs/KNOWLEDGE_PIPELINE.md)
- [Implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md)

## Security

- Never commit `.env`, API keys, GitHub tokens, private documents, or real customer/employer data.
- Use synthetic engineering examples in screenshots and demos.
- Rotate any credential that may have been exposed in Git history; deleting it from the latest file is not sufficient.
- Review the full Git history and repository contents before changing this repository's visibility to public.

---

Built for the **Build with Google Gemini Hackathon — PS01: Voice-Powered Enterprise Knowledge & Decision Agent**.

# ForgeVoice

> **Voice-First Engineering Knowledge & Decision Assistant**  
> *Build with Google Gemini Hackathon — PS01: Voice-Powered Enterprise Knowledge & Decision Agent*

ForgeVoice acts like a senior engineering colleague in the lab: it listens to natural conversations (including English–Hindi and English–Kannada code-switching), retrieves versioned technical knowledge, surfaces conflicts between outdated wikis and active runbooks, cites its sources, and drafts engineering actions (such as GitHub Issues) that execute **only** after explicit human approval.

## Current Status: Phase 3 Local Knowledge Pipeline
This repository currently contains the **clean foundation build**:
- **Backend**: Runnable FastAPI service with `/health`, `/api/v1` endpoints, environment configuration, structured JSON logging, Pydantic schemas, pytest coverage, local document ingestion, sentence-transformer embeddings, vector retrieval, citations, and conflict detection. Gemini text generation remains optional; Gemini Live audio, pgvector, and GitHub calls remain out of scope.
- **Frontend**: Runnable React + TypeScript + Vite interface using **mock data** and simulated microphone states (`idle`, `listening`, `processing`, `speaking`).
- **Docs**: Architecture, voice streaming/barge-in, knowledge/conflict pipeline, and roadmap documentation under [`docs/`](./docs/).

## Project Structure

```text
forgeVoice/
├── backend/
│   ├── app/
│   │   ├── api/            # /health and /api/v1 routers + DI
│   │   ├── core/           # Config, structured JSON logging, exceptions
│   │   ├── integrations/   # GitHubIssuesClient interface & stub
│   │   ├── models/         # Pydantic v2 schemas
│   │   ├── services/       # GeminiLive, KnowledgeRetrieval, ActionApproval
│   │   └── main.py         # FastAPI app factory
│   ├── tests/              # Pytest API & contract tests
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Status bar, MicControl, MessageList, Citations, Actions
│   │   ├── hooks/          # Workspace state & simulated voice hook
│   │   ├── pages/          # WorkspacePage
│   │   ├── services/       # Health check client & synthetic mock data
│   │   ├── styles/         # Dark engineering UI stylesheet
│   │   └── types/          # TypeScript domain models
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── docs/                   # Architecture & pipeline documentation
├── .env.example
└── .gitignore
```

## Quick Start

### 1. Environment Variables
Copy the root template into the backend directory. Keep the real file untracked:
```bash
cp .env.example backend/.env
```

For offline development and tests, keep:

```env
USE_MOCK_SERVICES=true
```

To enable Gemini text generation, set these backend-only values in `backend/.env`:

```env
USE_MOCK_SERVICES=false
GEMINI_API_KEY=your_real_gemini_api_key
GEMINI_TEXT_MODEL=gemini-2.5-flash
```

Never put `GEMINI_API_KEY` in frontend code or any `VITE_*` variable. The backend reads it from application settings and sends requests to Google.

### 2. Run the Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Verify health: `GET http://127.0.0.1:8000/health` (interactive OpenAPI docs at `http://127.0.0.1:8000/docs`).

### 3. Knowledge API

The local pipeline seeds three synthetic engineering documents on first use. It supports Markdown and plain text ingestion:

```powershell
$body = @{
  source_id = "SRC-LOCAL-001"
  title = "Device A Recovery Runbook"
  content = "# Recovery\n\nBuild 4.8.2 is approved for Device A recovery after the signed-image check."
  source_type = "runbook"
  format = "markdown"
  version = "v1.0"
  updated_at = "2026-12-05T10:00:00Z"
  author = "Release Engineering"
  status = "active"
} | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/api/v1/knowledge/documents -Method Post -ContentType "application/json" -Body $body

$query = @{ query = "Is build 4.8.2 approved for Device A recovery?"; top_k = 5; include_deprecated = $true } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/api/v1/knowledge/query -Method Post -ContentType "application/json" -Body $query
```

`/api/v1/knowledge/search` returns local vector-retrieval citations. `/api/v1/knowledge/query` adds retrieved context, source metadata, conflict notices, and either a Gemini answer or a clearly labelled deterministic demo answer when Gemini is unavailable.

The default test suite never calls Google. To explicitly verify a real Gemini request, from `backend` run:

```powershell
$env:USE_MOCK_SERVICES="false"
$env:RUN_GEMINI_INTEGRATION="1"
.\.venv\Scripts\python.exe -m pytest -m integration -s
```

This requires a valid `GEMINI_API_KEY` in `backend/.env` and may consume API quota.

### 4. Run the Frontend (React + Vite)
Requires Node.js 18+ and `npm`:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. To build for production:
```powershell
npm run build
```

## Documentation
- [`docs/PROJECT_OVERVIEW.md`](./docs/PROJECT_OVERVIEW.md)
- [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)
- [`docs/VOICE_PIPELINE.md`](./docs/VOICE_PIPELINE.md)
- [`docs/KNOWLEDGE_PIPELINE.md`](./docs/KNOWLEDGE_PIPELINE.md)
- [`docs/IMPLEMENTATION_ROADMAP.md`](./docs/IMPLEMENTATION_ROADMAP.md)

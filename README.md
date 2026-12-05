# ForgeVoice

> **Voice-First Engineering Knowledge & Decision Assistant**  
> *Build with Google Gemini Hackathon — PS01: Voice-Powered Enterprise Knowledge & Decision Agent*

ForgeVoice acts like a senior engineering colleague in the lab: it listens to natural conversations (including English–Hindi and English–Kannada code-switching), retrieves versioned technical knowledge, surfaces conflicts between outdated wikis and active runbooks, cites its sources, and drafts engineering actions (such as GitHub Issues) that execute **only** after explicit human approval.

## Current Status: Phase 1 Foundation
This repository currently contains the **clean foundation build**:
- **Backend**: Runnable FastAPI service with `/health`, `/api/v1` stub endpoints, environment configuration, structured JSON logging, Pydantic schemas, service/integration interfaces, and pytest coverage. External Gemini, pgvector, and GitHub calls are **stubbed** and disabled.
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
Copy `.env.example` to `.env` if you want to customize local settings (defaults work out of the box in stub/mock mode):
```bash
cp .env.example .env
```

### 2. Run the Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Verify health: `GET http://127.0.0.1:8000/health` (interactive OpenAPI docs at `http://127.0.0.1:8000/docs`).

### 3. Run the Frontend (React + Vite)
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

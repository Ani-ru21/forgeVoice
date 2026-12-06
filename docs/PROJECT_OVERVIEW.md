# ForgeVoice — Project Overview

## Vision
**ForgeVoice** is a voice-first engineering knowledge and decision assistant designed to act like a knowledgeable senior engineering colleague on the lab bench or during live debugging sessions. It listens to natural, multi-turn technical conversations, searches internal engineering documentation and issue trackers, surfaces outdated or conflicting guidance, explains answers with grounded citations, and drafts follow-up actions (such as GitHub Issues) that execute only after explicit human approval.

## Hackathon Context & Judges' Feedback Alignment
Shortlisted for **PS01: Voice-Powered Enterprise Knowledge & Decision Agent** (Build with Google Gemini Hackathon), ForgeVoice is structured directly around the six evaluation criteria:

1. **Native Audio-to-Audio Streaming**: Bidirectional WebSocket relay between the browser AudioWorklet and the **Gemini Live API** (`backend/app/services/gemini_live.py`).
2. **Pauses, Interruptions & Mid-Sentence Barge-In**: Client-side + server-side Voice Activity Detection (VAD) and output ring-buffer flushing so engineers can interrupt naturally mid-explanation.
3. **Multilingual & Code-Switched Queries**: Prompts, acoustic turn handling, and retrieval query normalization tailored for English as well as **English–Hindi (`en-hi`)** and **English–Kannada (`en-kn`)** code-switching common in Indian engineering labs.
4. **Noisy Engineering Lab Environments**: Acoustic echo cancellation (AEC), noise suppression constraints, configurable VAD energy/hangover thresholds, and push-to-talk fallback.
5. **Real Wiki & Ticket Integration**: Grounded retrieval across runbooks/wikis plus **GitHub Issues** (`backend/app/integrations/github_issues.py`).
6. **Mandatory Human Approval Before Creating Issues**: Strict state machine (`pending_approval -> approved | rejected -> executed`) enforced in `ActionApprovalService` so no external ticket is ever created autonomously.

## Foundation Scope vs. Future Phases
In this **Foundation** phase:
- The FastAPI backend, Pydantic domain contracts, service/integration interfaces, and tests are runnable offline using deterministic stubs.
- The React + TypeScript + Vite frontend provides the engineering workspace, native Live audio controls, citations, conflicts, and approval UI.
- Gemini Live audio is implemented as an opt-in server-side WebSocket relay; pgvector, RAG function calling, and GitHub tool calling remain out of scope for Phase 6A.

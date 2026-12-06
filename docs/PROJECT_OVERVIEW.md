# ForgeVoice — Project Overview

## Vision
**ForgeVoice** is a voice-first engineering assistant prototype designed for live technical conversations. The verified demo captures browser microphone audio, relays it through FastAPI to Gemini Live, supports multi-turn conversation and barge-in, and keeps credentials on the backend. Knowledge retrieval and GitHub modules exist separately and are not connected to the current voice path.

## Hackathon Context & Judges' Feedback Alignment
Shortlisted for **PS01: Voice-Powered Enterprise Knowledge & Decision Agent** (Build with Google Gemini Hackathon), ForgeVoice is structured directly around the six evaluation criteria:

1. **Native Audio-to-Audio Streaming**: Bidirectional WebSocket relay between the browser AudioWorklet and the **Gemini Live API** (`backend/app/services/gemini_live_audio.py`).
2. **Pauses, Interruptions & Mid-Sentence Barge-In**: Gemini server-side activity detection, bounded playback buffering, and interruption generation tracking keep the session alive while stale assistant output is discarded.
3. **Configured Voice Prompting**: The Live system instruction preserves technical identifiers and mentions English/Hindi/Kannada code-switching, but multilingual accuracy has not been formally benchmarked.
4. **Experimental Knowledge and GitHub Modules**: Local retrieval, citations, conflict detection, and explicit human-approved GitHub actions are available through separate APIs, but are not voice-grounded or release-verified against live external systems.

## Foundation Scope vs. Future Phases
Current limitations:
- The local RAG index is in-memory and is not connected to Gemini Live; voice responses do not include knowledge-base citations.
- PostgreSQL/pgvector, durable transcript/session storage, production authentication, deployment and observability are not configured.
- Live GitHub issue creation has not been verified against a dedicated sandbox repository.
- No formal noisy-environment or multilingual accuracy benchmark has been run.

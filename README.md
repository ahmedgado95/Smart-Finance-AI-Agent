# Smart-Finance-AI-Agent

A production-grade personal finance AI agent built with FastAPI, SQLite, Pydantic, and the Google Gemini API.

## Progress

### Phase 1 — Foundations
- [x] Project setup (`.venv`, `FastAPI`, `requirements.txt`, `.gitignore`)
- [x] Structured Outputs (`POST /parse-expense` using Gemini API & Pydantic)
- [x] Database integration (SQLite — `GET /expenses`)
- [x] Tool Calling & AI Agent queries (`POST /ask`)
- [x] Async SSE Streaming (`POST /ask/stream`)

### Phase 2 — Intermediate AI Engineering
- [x] Conversation Memory (`chat_history` & `session_id`)
- [x] Action Tools (Add / Update / Delete expenses via chat)
- [x] Date Filtering & Spending Analytics
- [x] Refactoring & Production Architecture (`config.py`, `services/`, `routers/`)

### Phase 3 — Advanced AI Engineering
- [x] Logging & Tool Call Observability
- [x] Automated Tests / Evaluation
- [x] Docker & Deployment Setup
# Smart-Finance-AI-Agent

A production-grade personal finance AI agent built with FastAPI, SQLite, Qdrant (RAG), Pydantic, and the Google Gemini API.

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

### Phase 4 — Production RAG
- [x] Embeddings & Vector Similarity (`gemini-embedding-001` via `google-genai`)
- [x] Qdrant Vector Database (Docker via `docker-compose.yml` on port `6333`)
- [x] Document Ingestion Pipeline (`.md`, `.txt`, `.pdf` -> chunking with overlap -> Qdrant `finance_docs`)
- [x] RAG Endpoints (`POST /rag/ingest`, `POST /rag/search`)
- [x] RAG Tool Integration (`search_finance_docs` connected to AI Agent with source citations)
- [x] Hybrid Search (Keyword + Vector) & Reranking

### Phase 5 — Evaluation & Guardrails
- [x] RAG Retrieval Evaluation Harness (`eval/rag_eval_set.json`, `eval/eval_rag.py` — Hit@K, MRR, Keyword Recall)
- [x] Grounding & Refusal Guardrails (unanswerable/out-of-scope handling)

### Phase 6 — Multi-Agent Orchestration (LangGraph)
- [x] LangGraph Router State Graph (`app/services/graph_agent.py` — `router`, `policy`, `expenses`, `general` nodes)
- [x] Wire `expenses_node` to SQLite tools & `policy_node` to Gemini synthesis (via FastAPI endpoint)

### Release — MVP `v1.0-mvp`
- [x] End-to-End Smoke Test (`eval/smoke_test.py`)
- [x] Git Tag `v1.0-mvp`
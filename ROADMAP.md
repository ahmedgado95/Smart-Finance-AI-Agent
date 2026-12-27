# Applied AI Engineering Roadmap (16 Weeks)

> **Goal:** Build a production-ready AI Agent backed by RAG, Tool Calling, Evals, and Observability — ready to demo to companies.

## Phase 1: Python Backend & LLM Foundations (Weeks 1–4)
- [ ] Setup Python 3.13 + virtual environment (`uv` or `venv`) + FastAPI
- [ ] Master Async/Await in Python & SSE Streaming endpoints
- [ ] Structured Outputs using Pydantic & OpenAI/Gemini APIs
- [ ] Implement Function Calling / Tool Use manually (no heavy frameworks yet)
- [ ] **Deliverable:** A FastAPI service that accepts user input, calls 2 custom tools, and streams structured responses.

## Phase 2: Production RAG (Weeks 5–8)
- [ ] Understand Embeddings & Vector Similarity
- [ ] Setup Qdrant or Chroma locally (Docker)
- [ ] Build an ingestion pipeline (PDF/Markdown -> Chunking -> Embeddings)
- [ ] Implement Hybrid Search (Keyword + Vector) & Reranking
- [ ] **Deliverable:** A Q&A engine over a custom knowledge base with exact source citations.

## Phase 3: AI Agents with LangGraph (Weeks 9–12)
- [ ] Learn Graph-based workflows: Nodes, Edges, and Conditional Routing
- [ ] Implement State Management & Agent Memory (Short-term & Long-term)
- [ ] Connect your Phase 2 RAG pipeline as a Tool for the Agent
- [ ] Add Human-in-the-Loop approval for critical actions
- [ ] **Deliverable:** Multi-step autonomous Agent that plans, searches, executes tools, and handles errors gracefully.

## Phase 4: Evals, Production & Showcase (Weeks 13–16)
- [ ] Add Observability & Tracing (LangSmith or Arize Phoenix)
- [ ] Create an Evaluation Dataset (20–30 test cases) to measure accuracy & hallucination
- [ ] Track Token Usage, Cost per request, and Latency
- [ ] Dockerize the entire app & write a clean README with architecture diagram
- [ ] **Bonus (Mobile Edge):** Connect the Agent API to a lightweight iOS/SwiftUI client
- [ ] **Deliverable:** Deployed Demo + GitHub Repo + LinkedIn/Medium Case Study.
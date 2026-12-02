# AURA RAG — Citation-Grounded Agent Platform

> **Zero-Gravity Glass** Retrieval-Augmented Generation platform with hybrid `pgvector` + BM25 search, cross-encoder reranking, post-generation NLI citation verification, composite confidence scoring, web search fallback, and a self-learning feedback loop.

---

## Quickstart (Under 5 Commands)

```bash
# 1. Clone and configure environment
cp .env.example .env

# 2. Run Backend (FastAPI + SQLAlchemy + In-Memory/pgvector)
cd backend && pip install -r requirements.txt && uvicorn main:app --reload --port 8000

# 3. Run Frontend (Next.js 15 + Three.js + Tailwind)
cd frontend && pnpm install && pnpm dev
```

Or launch the full Docker stack (`PostgreSQL + pgvector`, `Redis`, `FastAPI`, `Worker`, `Next.js`, `Prometheus`):
```bash
docker compose -f infra/docker-compose.yml up --build -d
```

---

## System Architecture

```mermaid
flowchart TD
    UI[Zero-Gravity Glass UI - Next.js 15 + Three.js] --> API[FastAPI Async Gateway]
    API --> Rewrite[Query Rewriter / Expansion]
    Rewrite --> Retrieve[Hybrid Search: Dense + BM25 RRF]
    Retrieve --> Rerank[Cross-Encoder + MMR Packing]
    Rerank --> Generate[Structured Citation Generation]
    Generate --> Verify[Entailment Verifier]
    Verify --> Score{Composite Confidence}
    Score -->|HIGH >= 0.75| Finalize[Grounded Response]
    Score -->|MEDIUM 0.50-0.75| Warn[Verify Warning Badge]
    Score -->|LOW < 0.50| Fallback[Web Search Fallback]
    Fallback --> Finalize
```

---

## Key Features
- **Clean Backend (`api/ -> services/ -> domain/ -> infrastructure/`)**: Swappable `IVectorStore`, `ILLMProvider`, `IEmbeddingProvider`, `IRerankerProvider`, and `ISearchProvider`.
- **Citation Verification & Confidence Scoring**: Every claim is checked for entailment against `[1]`, `[2]` chunks before scoring.
- **Self-Learning Loop**: Knowledge-gap queue, semantic answer cache, and shadow-gated model registry (`nDCG@10` +3% promotion rule).
- **Zero-Gravity Glass UI**: Reactive 3D Three.js NeuralOrb, split-pane citation inspector, radial confidence gauge, and `Cmd+K` command palette.

---

## Roadmap
- [x] Core Auth, Multi-Tenant Workspaces, Ingestion & Hybrid Retrieval
- [x] Citation Verification, Confidence Scoring & Web Search Fallback
- [x] Zero-Gravity Glass Frontend + Vercel Deployment
- [ ] Distributed Celery Workers & OpenTelemetry Collector Integration

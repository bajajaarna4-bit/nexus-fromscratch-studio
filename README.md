# NEXUS-ReAct: Production-Grade ReAct Planning Agent Platform

A full-stack autonomous planning agent system powered by an explicit **Observe → Think → Act → Reflect** state machine, zero-trust AST/SSRF sandboxing, a 4-tier graceful degradation ladder, trajectory distillation, and a futuristic 60fps Three.js + Framer Motion UI.

---

## Architecture

```mermaid
flowchart TD
    User([User / Browser UI]) -->|JWT / WebSocket / SSE| API[FastAPI Gateway /api/v1]
    API --> Engine[ReAct State Machine Engine]
    Engine --> Observe[OBSERVE: Memory & Context]
    Observe --> Think[THINK: Pydantic v2 Plan]
    Think --> Act[ACT: Sandboxed Tool Registry]
    Act --> Reflect[REFLECT: Critic Pass & Stall Detection]
    Reflect -->|Continue / Replan| Observe
    Reflect -->|Verified| Finish[FINISH]
    Reflect -->|Limits / Failures| Degrade[DEGRADE: 4-Tier Ladder]
```

## Quickstart (Local Development)

### 1. Backend (FastAPI + ReAct Engine)
```bash
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- **API Docs (Swagger)**: `http://127.0.0.1:8000/docs`
- **Health Check**: `http://127.0.0.1:8000/health`
- **Prometheus Metrics**: `http://127.0.0.1:8000/api/v1/observability/metrics`

### 2. Frontend (React + Vite + Three.js + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
- **Mission Control UI**: `http://127.0.0.1:3000`

### 3. Docker Compose (Full Stack)
```bash
docker compose -f infra/docker-compose.yml up --build
```

## Running Tests
```bash
python backend/run_tests.py
```

## Pre-Loaded Showcase Scenarios
1. **Scenario A (Nominal Multi-Step Loop)**: Queries `quarterly_sales_2026`, computes Q4 revenue via `math_calculator`, passes Critic evaluation, and finishes.
2. **Scenario B (Self-Critique Rejection & Replan)**: Attempts an ungrounded demographic answer; Critic scores grounding at 0.15, rejects, and forces replanning with `knowledge_search`.
3. **Scenario C (4-Tier Graceful Degradation)**: Simulates computational failure; progresses through retry backoff (L1), tool fallback routing (L2), plan simplification (L3), and partial delivery (L4).

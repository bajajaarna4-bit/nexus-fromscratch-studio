from typing import Any

from domain.interfaces.vector_store import VectorRecord
from infrastructure.embeddings.mock_provider import MockEmbeddingProvider
from infrastructure.llm.mock_client import MockLLMProvider
from infrastructure.rerankers.lexical_reranker import LexicalCrossEncoderReranker
from infrastructure.search.mock_search import MockSearchProvider
from infrastructure.vector_stores.in_memory_store import InMemoryVectorStore
from services.agent.orchestrator import AgentOrchestrator


def _sync(coro: Any) -> Any:
    try:
        coro.send(None)
    except StopIteration as stop:
        return stop.value
    raise AssertionError("Expected synchronous completion")


def _make_orchestrator(store: InMemoryVectorStore) -> AgentOrchestrator:
    return AgentOrchestrator(
        vector_store=store,
        embedder=MockEmbeddingProvider(dim=256),
        reranker=LexicalCrossEncoderReranker(),
        llm=MockLLMProvider(),
        search_provider=MockSearchProvider(),
        high_threshold=0.75,
        medium_threshold=0.50,
    )


def test_orchestrator_grounded_kb_answer() -> None:
    store = InMemoryVectorStore()
    embedder = MockEmbeddingProvider(dim=256)
    text = "Employees receive 20 days of annual paid vacation and 10 sick days."
    emb = _sync(embedder.embed_texts([text]))[0]
    _sync(
        store.upsert(
            [
                VectorRecord(
                    "c1",
                    "ws-1",
                    "doc-1",
                    text,
                    emb,
                    {"doc_title": "Employee Handbook", "page_number": 4},
                )
            ]
        )
    )

    orch = _make_orchestrator(store)
    res = _sync(orch.run("ws-1", "How many days of annual paid vacation do employees receive?"))
    assert res.used_web_fallback is False
    assert res.confidence.score >= 0.50
    assert len(res.citations) >= 1
    assert res.citations[0].source_type == "knowledge_base"
    assert any(s.step == "verify" for s in res.trace)


def test_orchestrator_triggers_web_fallback_on_empty_kb() -> None:
    store = InMemoryVectorStore()
    orch = _make_orchestrator(store)
    res = _sync(orch.run("ws-empty", "What is pgvector hybrid search?"))
    assert res.used_web_fallback is True
    assert len(res.citations) >= 1
    assert res.citations[0].source_type == "web"
    assert any(s.step == "fallback" for s in res.trace)


def test_orchestrator_honest_refusal_when_no_sources() -> None:
    store = InMemoryVectorStore()
    orch = _make_orchestrator(store)
    res = _sync(orch.run("ws-empty", "impossible_nonexistent_xyz_999"))
    assert res.confidence.tier == "LOW"
    assert "couldn't find reliable evidence" in res.answer.lower()
    assert len(res.suggested_followups) == 3

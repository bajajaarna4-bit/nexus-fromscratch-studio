from typing import Any

from domain.interfaces.vector_store import VectorRecord
from infrastructure.embeddings.mock_provider import MockEmbeddingProvider
from infrastructure.llm.mock_client import MockLLMProvider
from infrastructure.rerankers.lexical_reranker import LexicalCrossEncoderReranker
from infrastructure.vector_stores.in_memory_store import InMemoryVectorStore
from services.generation.cited_generator import CitedGenerator
from services.retrieval.bm25 import score_bm25
from services.retrieval.hybrid_retriever import HybridRetriever, reciprocal_rank_fusion
from services.retrieval.reranker import RerankAndPackService


def _sync(coro: Any) -> Any:
    try:
        coro.send(None)
    except StopIteration as stop:
        return stop.value
    raise AssertionError("Expected synchronous completion")


def test_bm25_and_rrf_fusion() -> None:
    docs = [
        ("d1", "AURA RAG uses pgvector HNSW and BM25 hybrid search."),
        ("d2", "Chocolate brownies require cocoa powder and butter."),
        ("d3", "Reciprocal rank fusion combines dense and sparse retrieval."),
    ]
    bm25_scores = score_bm25("hybrid search pgvector", docs)
    assert bm25_scores[0][0] == "d1"

    fused = reciprocal_rank_fusion(["d3", "d1"], ["d1", "d3"])
    assert set(fused.keys()) == {"d1", "d3"}
    assert fused["d1"] > 0


def test_hybrid_retrieval_rerank_and_cited_generation() -> None:
    store = InMemoryVectorStore()
    embedder = MockEmbeddingProvider(dim=256)
    llm = MockLLMProvider()
    reranker = LexicalCrossEncoderReranker()

    texts = [
        "All employees receive 20 days of paid time off per year starting on their hire date.",
        "API keys must be rotated every 90 days and stored in a secrets manager.",
    ]
    embs = _sync(embedder.embed_texts(texts))
    _sync(
        store.upsert(
            [
                VectorRecord("c1", "ws-hr", "doc-hr", texts[0], embs[0], {"doc_title": "HR Policy", "page_number": 1}),
                VectorRecord("c2", "ws-hr", "doc-sec", texts[1], embs[1], {"doc_title": "Security SOP", "page_number": 3}),
            ]
        )
    )

    retriever = HybridRetriever(store, embedder)
    retrieved = _sync(retriever.retrieve("ws-hr", ["How many days of paid time off do employees receive?"], top_k=5))
    assert len(retrieved) == 2

    packer = RerankAndPackService(reranker)
    packed = _sync(packer.rerank_and_select("paid time off employees", retrieved, top_k=2))
    assert packed[0].chunk_id == "c1"

    gen = CitedGenerator(llm)
    result = _sync(gen.generate_cited("How many days of paid time off do employees receive?", packed))
    assert "[1]" in result.answer
    assert len(result.claims) >= 1
    assert 1 in result.claims[0].citation_ids

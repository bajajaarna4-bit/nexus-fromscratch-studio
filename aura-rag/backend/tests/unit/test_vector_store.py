
from domain.interfaces.vector_store import VectorRecord
from infrastructure.embeddings.mock_provider import MockEmbeddingProvider
from infrastructure.vector_stores.in_memory_store import InMemoryVectorStore


def _embed_sync(provider: MockEmbeddingProvider, texts: list[str]) -> list[list[float]]:
    # Pure CPU deterministic embedding helper without creating an asyncio socketpair loop
    return [provider._embed_one(t) for t in texts]


def test_mock_embedding_similarity_prefers_matching_terms() -> None:
    provider = MockEmbeddingProvider(dim=256)
    vecs = _embed_sync(
        provider,
        [
            "pgvector hybrid search with reciprocal rank fusion",
            "chocolate cake baking recipe with vanilla",
            "reciprocal rank fusion and pgvector search",
        ],
    )
    q, unrelated, related = vecs
    sim_related = sum(a * b for a, b in zip(q, related, strict=False))
    sim_unrelated = sum(a * b for a, b in zip(q, unrelated, strict=False))
    assert sim_related > sim_unrelated


def test_in_memory_vector_store_workspace_isolation_and_delete() -> None:
    store = InMemoryVectorStore()
    provider = MockEmbeddingProvider(dim=256)
    e1, e2 = _embed_sync(provider, ["quarterly revenue increased by 20%", "employee vacation policy"])

    # Direct coroutine execution for simple in-memory async methods using .send(None)
    def run_coro(coro):
        try:
            coro.send(None)
        except StopIteration as stop:
            return stop.value
        raise AssertionError("Expected synchronous completion")

    upserted = run_coro(
        store.upsert(
            [
                VectorRecord("c1", "ws-1", "doc-1", "quarterly revenue increased by 20%", e1, {"page": 1}),
                VectorRecord("c2", "ws-2", "doc-2", "employee vacation policy", e2, {"page": 2}),
            ]
        )
    )
    assert upserted == 2

    hits_ws1 = run_coro(store.search("ws-1", e1, top_k=5))
    assert len(hits_ws1) == 1
    assert hits_ws1[0].chunk_id == "c1"

    deleted = run_coro(store.delete_by_document("ws-1", "doc-1"))
    assert deleted == 1
    assert run_coro(store.search("ws-1", e1, top_k=5)) == []

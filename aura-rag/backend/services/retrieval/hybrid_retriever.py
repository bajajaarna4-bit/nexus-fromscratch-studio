from dataclasses import dataclass, field
from typing import Any

from domain.interfaces.embedding_provider import IEmbeddingProvider
from domain.interfaces.vector_store import IVectorStore, VectorSearchResult
from services.retrieval.bm25 import score_bm25


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    workspace_id: str
    content: str
    dense_score: float
    sparse_score: float
    rrf_score: float
    metadata: dict[str, Any] = field(default_factory=dict)


def reciprocal_rank_fusion(
    dense_ids: list[str],
    sparse_ids: list[str],
    k: int = 60,
) -> dict[str, float]:
    """Fuse dense and sparse rankings via Reciprocal Rank Fusion (RRF)."""
    scores: dict[str, float] = {}
    for rank, cid in enumerate(dense_ids, start=1):
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
    for rank, cid in enumerate(sparse_ids, start=1):
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
    return scores


class HybridRetriever:
    """Hybrid Dense + Sparse BM25 retriever fused via Reciprocal Rank Fusion."""

    def __init__(
        self,
        vector_store: IVectorStore,
        embedding_provider: IEmbeddingProvider,
        rrf_k: int = 60,
    ) -> None:
        self.vector_store = vector_store
        self.embedder = embedding_provider
        self.rrf_k = rrf_k

    async def retrieve(
        self,
        workspace_id: str,
        queries: list[str],
        top_k: int = 20,
        filters: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        if not queries:
            return []

        primary_query = queries[0]
        query_embeddings = await self.embedder.embed_texts(queries)

        # Gather dense results across expanded queries
        dense_pool: dict[str, VectorSearchResult] = {}
        dense_ranked_ids: list[str] = []
        for q_emb in query_embeddings:
            hits = await self.vector_store.search(
                workspace_id=workspace_id,
                query_embedding=q_emb,
                top_k=top_k,
                filters=filters,
            )
            for hit in hits:
                if hit.chunk_id not in dense_pool or hit.score > dense_pool[hit.chunk_id].score:
                    dense_pool[hit.chunk_id] = hit
                if hit.chunk_id not in dense_ranked_ids:
                    dense_ranked_ids.append(hit.chunk_id)

        if not dense_pool:
            return []

        # Sparse BM25 scoring over candidate pool
        bm25_inputs = [(cid, res.content) for cid, res in dense_pool.items()]
        bm25_ranked = score_bm25(primary_query, bm25_inputs)
        sparse_scores_map = dict(bm25_ranked)
        sparse_ranked_ids = [cid for cid, sc in bm25_ranked if sc > 0.0]

        fused = reciprocal_rank_fusion(dense_ranked_ids, sparse_ranked_ids, k=self.rrf_k)

        results: list[RetrievedChunk] = []
        for cid, rrf_val in fused.items():
            vr = dense_pool[cid]
            results.append(
                RetrievedChunk(
                    chunk_id=vr.chunk_id,
                    document_id=vr.document_id,
                    workspace_id=vr.workspace_id,
                    content=vr.content,
                    dense_score=vr.score,
                    sparse_score=sparse_scores_map.get(cid, 0.0),
                    rrf_score=rrf_val,
                    metadata=vr.metadata,
                )
            )

        results.sort(key=lambda r: r.rrf_score, reverse=True)
        return results[:top_k]

import re

from domain.interfaces.reranker_provider import IRerankerProvider, RerankCandidate, RerankedItem
from services.retrieval.hybrid_retriever import RetrievedChunk


def _jaccard(a: str, b: str) -> float:
    sa = set(re.findall(r"[a-z0-9]+", a.lower()))
    sb = set(re.findall(r"[a-z0-9]+", b.lower()))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


class RerankAndPackService:
    """Cross-encoder reranking, MMR diversity filtering, and token-budget context packing."""

    def __init__(self, reranker: IRerankerProvider, mmr_lambda: float = 0.75) -> None:
        self.reranker = reranker
        self.mmr_lambda = mmr_lambda

    async def rerank_and_select(
        self,
        query: str,
        candidates: list[RetrievedChunk],
        top_k: int = 6,
        max_context_chars: int = 12000,
    ) -> list[RerankedItem]:
        if not candidates:
            return []

        rerank_inputs = [
            RerankCandidate(
                chunk_id=c.chunk_id,
                content=c.content,
                base_score=min(1.0, c.dense_score * 0.7 + min(1.0, c.rrf_score * 30.0) * 0.3),
                metadata={**c.metadata, "document_id": c.document_id, "dense_score": c.dense_score},
            )
            for c in candidates
        ]
        reranked = await self.reranker.rerank(query, rerank_inputs, top_k=min(len(rerank_inputs), top_k * 2))

        # Maximal Marginal Relevance (MMR) diversity selection + token budget packing
        selected: list[RerankedItem] = []
        remaining = list(reranked)
        used_chars = 0

        while remaining and len(selected) < top_k:
            best_idx = 0
            best_mmr = -1e9
            for idx, item in enumerate(remaining):
                max_sim = max((_jaccard(item.content, s.content) for s in selected), default=0.0)
                mmr_score = self.mmr_lambda * item.rerank_score - (1.0 - self.mmr_lambda) * max_sim
                if mmr_score > best_mmr:
                    best_mmr = mmr_score
                    best_idx = idx

            chosen = remaining.pop(best_idx)
            if used_chars + len(chosen.content) > max_context_chars and selected:
                break
            selected.append(chosen)
            used_chars += len(chosen.content)

        return selected

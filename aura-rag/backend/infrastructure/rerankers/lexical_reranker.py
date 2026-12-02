import re

from domain.interfaces.reranker_provider import IRerankerProvider, RerankCandidate, RerankedItem


class LexicalCrossEncoderReranker(IRerankerProvider):
    """Fast, zero-dependency cross-interaction reranker scoring term + bigram + base_score."""

    async def rerank(
        self,
        query: str,
        candidates: list[RerankCandidate],
        top_k: int = 8,
    ) -> list[RerankedItem]:
        q_tokens = re.findall(r"[a-z0-9]+", query.lower())
        q_set = set(q_tokens)
        q_bigrams = set(zip(q_tokens, q_tokens[1:], strict=False))

        reranked: list[RerankedItem] = []
        for cand in candidates:
            c_tokens = re.findall(r"[a-z0-9]+", cand.content.lower())
            c_set = set(c_tokens)
            c_bigrams = set(zip(c_tokens, c_tokens[1:], strict=False))

            unigram_overlap = len(q_set & c_set) / max(1, len(q_set))
            bigram_overlap = len(q_bigrams & c_bigrams) / max(1, len(q_bigrams)) if q_bigrams else 0.0
            score = 0.55 * unigram_overlap + 0.25 * bigram_overlap + 0.20 * min(1.0, cand.base_score)

            reranked.append(
                RerankedItem(
                    chunk_id=cand.chunk_id,
                    content=cand.content,
                    rerank_score=round(min(1.0, score), 4),
                    base_score=cand.base_score,
                    metadata=cand.metadata,
                )
            )

        reranked.sort(key=lambda r: r.rerank_score, reverse=True)
        return reranked[:top_k]

from domain.interfaces.search_provider import ISearchProvider, WebSearchResult


class MockSearchProvider(ISearchProvider):
    """Deterministic web search fallback for offline dev and testing."""

    async def search(self, query: str, max_results: int = 5) -> list[WebSearchResult]:
        q_lower = query.lower()
        if "impossible_nonexistent_xyz_999" in q_lower:
            return []

        return [
            WebSearchResult(
                title=f"Live Web Reference: {query[:60]}",
                url="https://docs.aurarag.io/reference/web-fallback",
                snippet=(
                    f"Verified external documentation regarding '{query}': "
                    "AURA RAG supports hybrid pgvector + BM25 search, cross-encoder reranking, "
                    "and real-time citation verification."
                ),
                content=(
                    f"Verified external documentation regarding '{query}': "
                    "AURA RAG supports hybrid pgvector + BM25 search, cross-encoder reranking, "
                    "and real-time citation verification."
                ),
                score=0.82,
            )
        ][:max_results]

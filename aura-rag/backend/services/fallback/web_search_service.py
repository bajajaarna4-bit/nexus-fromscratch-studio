from domain.interfaces.reranker_provider import IRerankerProvider, RerankCandidate, RerankedItem
from domain.interfaces.search_provider import ISearchProvider


class WebSearchFallbackService:
    """Executes live web search, normalizes snippets, and reranks for grounded fallback."""

    def __init__(self, search_provider: ISearchProvider, reranker: IRerankerProvider) -> None:
        self.search_provider = search_provider
        self.reranker = reranker

    async def search_and_rerank(self, query: str, top_k: int = 4) -> list[RerankedItem]:
        web_hits = await self.search_provider.search(query, max_results=max(5, top_k))
        if not web_hits:
            return []

        candidates = [
            RerankCandidate(
                chunk_id=f"web-{idx}",
                content=hit.content or hit.snippet,
                base_score=hit.score,
                metadata={
                    "doc_title": hit.title,
                    "source_url": hit.url,
                    "source_type": "web",
                    "page_number": 1,
                    "dense_score": hit.score,
                },
            )
            for idx, hit in enumerate(web_hits, start=1)
        ]
        return await self.reranker.rerank(query, candidates, top_k=top_k)

    @staticmethod
    def build_refusal_followups(query: str) -> list[str]:
        return [
            f"Can you upload or specify the document that covers '{query[:50]}'?",
            "Would you like to narrow the question to a specific policy, date, or system?",
            "Should I search a specific external domain or documentation URL?",
        ]

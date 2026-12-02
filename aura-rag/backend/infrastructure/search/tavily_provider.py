import httpx

from domain.interfaces.search_provider import ISearchProvider, WebSearchResult


class TavilySearchProvider(ISearchProvider):
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def search(self, query: str, max_results: int = 5) -> list[WebSearchResult]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": self.api_key,
                    "query": query,
                    "max_results": max_results,
                    "include_raw_content": False,
                },
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])
            return [
                WebSearchResult(
                    title=r.get("title", "Web Result"),
                    url=r.get("url", ""),
                    snippet=r.get("content", "")[:350],
                    content=r.get("content", ""),
                    score=float(r.get("score", 0.75)),
                )
                for r in results
            ]

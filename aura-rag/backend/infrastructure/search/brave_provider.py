import httpx

from domain.interfaces.search_provider import ISearchProvider, WebSearchResult


class BraveSearchProvider(ISearchProvider):
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def search(self, query: str, max_results: int = 5) -> list[WebSearchResult]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={"X-Subscription-Token": self.api_key, "Accept": "application/json"},
                params={"q": query, "count": max_results},
            )
            resp.raise_for_status()
            web_results = resp.json().get("web", {}).get("results", [])
            return [
                WebSearchResult(
                    title=r.get("title", "Brave Result"),
                    url=r.get("url", ""),
                    snippet=r.get("description", "")[:350],
                    content=r.get("description", ""),
                    score=0.72,
                )
                for r in web_results
            ]

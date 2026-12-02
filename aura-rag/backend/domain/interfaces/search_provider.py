from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class WebSearchResult:
    title: str
    url: str
    snippet: str
    content: str
    score: float = 0.75


class ISearchProvider(ABC):
    """Provider-agnostic web search interface (Tavily, Brave, SerpAPI, Mock)."""

    @abstractmethod
    async def search(self, query: str, max_results: int = 5) -> list[WebSearchResult]:
        ...

from core.config import settings
from domain.interfaces.search_provider import ISearchProvider
from infrastructure.search.brave_provider import BraveSearchProvider
from infrastructure.search.mock_search import MockSearchProvider
from infrastructure.search.tavily_provider import TavilySearchProvider


def get_search_provider() -> ISearchProvider:
    provider = settings.SEARCH_FALLBACK_PROVIDER.lower()
    if provider == "tavily" and settings.TAVILY_API_KEY:
        return TavilySearchProvider(settings.TAVILY_API_KEY)
    if provider == "brave" and settings.BRAVE_SEARCH_API_KEY:
        return BraveSearchProvider(settings.BRAVE_SEARCH_API_KEY)
    return MockSearchProvider()

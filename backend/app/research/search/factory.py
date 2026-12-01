import logging

from app.config import settings
from app.research.search.base import SearchProvider, SearchProviderError
from app.research.search.brave import BraveSearchProvider
from app.research.search.mock_provider import MockSearchProvider
from app.research.search.searxng import SearXNGProvider

logger = logging.getLogger(__name__)


def get_search_provider(override_name: str | None = None) -> SearchProvider:
    provider_name = (override_name or settings.SEARCH_PROVIDER).lower().strip()

    if provider_name == "searxng":
        if not settings.SEARXNG_BASE_URL:
            raise SearchProviderError(
                "SearXNG search provider selected but SEARXNG_BASE_URL is not configured."
            )
        return SearXNGProvider(base_url=settings.SEARXNG_BASE_URL)
    elif provider_name == "brave":
        if not settings.BRAVE_SEARCH_API_KEY:
            raise SearchProviderError(
                "Brave Search provider selected but BRAVE_SEARCH_API_KEY is not configured."
            )
        return BraveSearchProvider(api_key=settings.BRAVE_SEARCH_API_KEY)
    elif provider_name in ("mock", "test"):
        return MockSearchProvider()
    else:
        raise SearchProviderError(
            f"Unsupported search provider '{provider_name}'. Supported providers: searxng, brave, mock."
        )

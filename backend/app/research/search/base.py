from abc import ABC, abstractmethod

from pydantic import BaseModel


class SearchProviderError(Exception):
    """Base exception for search provider errors."""

    pass


class SearchProviderUnavailableError(SearchProviderError):
    """Raised when the search provider is offline or unreachable."""

    pass


class SearchProviderRateLimitError(SearchProviderError):
    """Raised when the search provider responds with rate limit (HTTP 429)."""

    pass


class SearchProviderTimeoutError(SearchProviderError):
    """Raised when the search provider times out."""

    pass


class SearchProviderAuthError(SearchProviderError):
    """Raised when search provider authentication fails (e.g., invalid API key)."""

    pass


class RawSearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    engine: str = "searxng"
    original_rank: int
    published_date: str | None = None
    category: str = "general"
    language: str | None = None


class SearchProvider(ABC):
    """Abstract interface for all WebSift search providers."""

    @abstractmethod
    async def search(
        self,
        query: str,
        category: str = "general",
        language: str = "all",
        time_range: str | None = None,
        safesearch: int = 1,
        limit: int = 20,
    ) -> list[RawSearchResult]:
        """Executes a search query and returns normalized raw search candidates."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Checks if the search provider is healthy and reachable."""
        pass

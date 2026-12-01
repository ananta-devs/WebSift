import logging
from typing import Any

import httpx

from app.config import settings
from app.research.search.base import (
    RawSearchResult,
    SearchProvider,
    SearchProviderAuthError,
    SearchProviderError,
    SearchProviderRateLimitError,
    SearchProviderTimeoutError,
    SearchProviderUnavailableError,
)

logger = logging.getLogger(__name__)


class BraveSearchProvider(SearchProvider):
    """
    Optional SearchProvider adapter for Brave Search API v1.
    """

    BASE_URL = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self, api_key: str | None = None, timeout_seconds: float = 15.0):
        self.api_key = api_key or settings.BRAVE_SEARCH_API_KEY
        self.timeout = timeout_seconds

    def _map_freshness(self, time_range: str | None) -> str | None:
        if not time_range:
            return None
        mapping = {
            "day": "pd",
            "week": "pw",
            "month": "pm",
            "year": "py",
        }
        return mapping.get(time_range.lower().strip())

    def _map_safesearch(self, safesearch: int) -> str:
        if safesearch == 0:
            return "off"
        elif safesearch == 2:
            return "strict"
        return "moderate"

    async def search(
        self,
        query: str,
        category: str = "general",
        language: str = "all",
        time_range: str | None = None,
        safesearch: int = 1,
        limit: int = 20,
    ) -> list[RawSearchResult]:
        if not self.api_key:
            raise SearchProviderAuthError(
                "Brave Search API key is missing. Configure BRAVE_SEARCH_API_KEY."
            )

        if not query or not query.strip():
            raise SearchProviderError("Search query cannot be empty.")

        params: dict[str, Any] = {
            "q": query.strip(),
            "count": min(limit, 20),
            "safesearch": self._map_safesearch(safesearch),
        }

        freshness = self._map_freshness(time_range)
        if freshness:
            params["freshness"] = freshness

        if language and language.lower() != "all":
            params["search_lang"] = language.strip()

        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
            "User-Agent": settings.USER_AGENT,
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(self.BASE_URL, params=params, headers=headers)

                if response.status_code in (401, 403):
                    raise SearchProviderAuthError(
                        f"Brave Search API authentication failed (HTTP {response.status_code}). Check API key."
                    )
                if response.status_code == 429:
                    raise SearchProviderRateLimitError(
                        "Brave Search API rate limit exceeded (HTTP 429). Please retry later."
                    )
                if response.status_code >= 500:
                    raise SearchProviderUnavailableError(
                        f"Brave Search API upstream error (HTTP {response.status_code})."
                    )
                if response.status_code >= 400:
                    raise SearchProviderError(
                        f"Brave Search API error (HTTP {response.status_code}): {response.text[:200]}"
                    )

                data = response.json()

        except httpx.TimeoutException:
            raise SearchProviderTimeoutError(f"Brave Search API request timed out after {self.timeout}s.")
        except httpx.ConnectError as e:
            raise SearchProviderUnavailableError(f"Failed to connect to Brave Search API: {e}")
        except SearchProviderError:
            raise
        except Exception as e:
            raise SearchProviderError(f"Unexpected error communicating with Brave Search: {e}")

        results_list = data.get("web", {}).get("results", [])
        candidates: list[RawSearchResult] = []

        for idx, item in enumerate(results_list):
            if idx >= limit:
                break
            raw_url = item.get("url")
            if not raw_url:
                continue

            candidates.append(
                RawSearchResult(
                    title=item.get("title") or "Untitled",
                    url=raw_url,
                    snippet=item.get("description") or "",
                    engine="brave",
                    original_rank=idx + 1,
                    published_date=item.get("age") or None,
                    category=category,
                    language=language,
                )
            )

        return candidates

    async def health_check(self) -> bool:
        if not self.api_key:
            return False
        return True

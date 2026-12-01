import logging
from typing import Any

import httpx

from app.config import settings
from app.research.search.base import (
    RawSearchResult,
    SearchProvider,
    SearchProviderError,
    SearchProviderRateLimitError,
    SearchProviderTimeoutError,
    SearchProviderUnavailableError,
)

logger = logging.getLogger(__name__)


class SearXNGProvider(SearchProvider):
    """
    SearchProvider adapter for privately hosted SearXNG instances via JSON search API.
    """

    def __init__(self, base_url: str | None = None, timeout_seconds: float = 15.0):
        self.base_url = (base_url or settings.SEARXNG_BASE_URL).rstrip("/")
        self.timeout = timeout_seconds

    def _map_category(self, category: str) -> str:
        cat_lower = category.lower().strip()
        mapping = {
            "general": "general",
            "news": "news",
            "science": "science",
            "academic": "science",
        }
        return mapping.get(cat_lower, "general")

    def _map_language(self, language: str) -> str:
        lang = language.strip()
        if not lang or lang.lower() == "all":
            return "auto"
        return lang

    async def search(
        self,
        query: str,
        category: str = "general",
        language: str = "all",
        time_range: str | None = None,
        safesearch: int = 1,
        limit: int = 20,
    ) -> list[RawSearchResult]:
        if not query or not query.strip():
            raise SearchProviderError("Search query cannot be empty.")

        search_url = f"{self.base_url}/search"
        params: dict[str, Any] = {
            "q": query.strip(),
            "format": "json",
            "categories": self._map_category(category),
            "language": self._map_language(language),
            "safesearch": safesearch,
            "pageno": 1,
        }

        if time_range and time_range.strip():
            tr = time_range.strip().lower()
            if tr in ("day", "week", "month", "year"):
                params["time_range"] = tr

        headers = {
            "User-Agent": settings.USER_AGENT,
            "Accept": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(search_url, params=params, headers=headers)

                if response.status_code == 429:
                    raise SearchProviderRateLimitError(
                        "SearXNG search provider rate limit exceeded (HTTP 429). Please try again shortly."
                    )
                if response.status_code >= 500:
                    raise SearchProviderUnavailableError(
                        f"SearXNG server error (HTTP {response.status_code}). Search provider is currently degraded."
                    )
                if response.status_code >= 400:
                    raise SearchProviderError(
                        f"SearXNG request failed with HTTP status {response.status_code}."
                    )

                try:
                    data = response.json()
                except Exception as e:
                    raise SearchProviderError(f"Malformed JSON received from SearXNG search provider: {e}")

        except httpx.TimeoutException:
            logger.warning(f"SearXNG search timed out after {self.timeout}s.")
            raise SearchProviderTimeoutError(f"SearXNG search timed out after {self.timeout}s.")
        except httpx.ConnectError as e:
            logger.warning(f"SearXNG connection failed: {e}")
            raise SearchProviderUnavailableError(
                f"SearXNG instance unreachable at {self.base_url}. Verify that SearXNG is running."
            )
        except SearchProviderError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error communicating with SearXNG: {e}")
            raise SearchProviderError(f"Unexpected search provider error: {e}")

        results_list = data.get("results", [])
        candidates: list[RawSearchResult] = []

        for idx, item in enumerate(results_list):
            if idx >= limit:
                break
            raw_url = item.get("url")
            if not raw_url:
                continue

            title = item.get("title") or item.get("heading") or "Untitled"
            snippet = item.get("content") or item.get("snippet") or ""
            engine = item.get("engine") or "searxng"
            pub_date = item.get("publishedDate") or None

            candidates.append(
                RawSearchResult(
                    title=title,
                    url=raw_url,
                    snippet=snippet,
                    engine=engine,
                    original_rank=idx + 1,
                    published_date=pub_date,
                    category=category,
                    language=item.get("language") or language,
                )
            )

        return candidates

    async def health_check(self) -> bool:
        health_url = f"{self.base_url}/healthz"
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(health_url)
                if res.status_code < 400:
                    return True
                # If healthz endpoint doesn't exist, try ping search
                res2 = await client.get(f"{self.base_url}/search", params={"q": "ping", "format": "json"})
                return res2.status_code < 400
        except Exception:
            return False

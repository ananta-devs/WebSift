from app.research.search.base import (
    RawSearchResult,
    SearchProvider,
    SearchProviderAuthError,
    SearchProviderError,
    SearchProviderRateLimitError,
    SearchProviderTimeoutError,
    SearchProviderUnavailableError,
)


class MockSearchProvider(SearchProvider):
    """
    Deterministic offline SearchProvider adapter for tests and local development.
    """

    def __init__(
        self,
        canned_results: list[RawSearchResult] | None = None,
        force_error: str | None = None,
    ):
        self.canned_results = canned_results
        self.force_error = force_error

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

        if self.force_error == "rate_limit":
            raise SearchProviderRateLimitError("Mock provider rate limit triggered.")
        elif self.force_error == "timeout":
            raise SearchProviderTimeoutError("Mock provider search timeout.")
        elif self.force_error == "unavailable":
            raise SearchProviderUnavailableError("Mock provider service is unavailable.")
        elif self.force_error == "auth":
            raise SearchProviderAuthError("Mock provider authentication error.")
        elif self.force_error == "malformed":
            raise SearchProviderError("Mock provider returned malformed payload.")

        if self.canned_results is not None:
            return self.canned_results[:limit]

        # Generate realistic contextual candidates based on query terms
        clean_q = query.strip()
        slug = clean_q.lower().replace(" ", "-")

        sample_candidates = [
            RawSearchResult(
                title=f"{clean_q} - Comprehensive Research Guide & Overview",
                url=f"https://example.com/research/{slug}-guide",
                snippet=f"An in-depth analysis and technical summary of {clean_q} highlighting key principles.",
                engine="mock-engine",
                original_rank=1,
                published_date="2026-01-15",
                category=category,
                language=language,
            ),
            RawSearchResult(
                title=f"Recent Breakthroughs in {clean_q} (2026)",
                url=f"https://example.org/topics/{slug}-advancements",
                snippet=f"Latest breakthroughs and foundational concepts in {clean_q} across modern applications.",
                engine="mock-engine",
                original_rank=2,
                published_date="2026-02-10",
                category=category,
                language=language,
            ),
            RawSearchResult(
                title=f"Architecture & Systems Engineering: {clean_q}",
                url=f"https://techjournal.net/articles/{slug}-architecture",
                snippet=f"Detailed systems engineering review and performance evaluation for {clean_q}.",
                engine="mock-engine",
                original_rank=3,
                published_date="2026-02-28",
                category=category,
                language=language,
            ),
            RawSearchResult(
                title=f"Challenges and Open Problems in {clean_q}",
                url=f"https://academic-review.org/papers/{slug}-challenges",
                snippet=f"Comprehensive survey of challenges, tradeoffs, and open research questions in {clean_q}.",
                engine="mock-engine",
                original_rank=4,
                published_date="2026-03-01",
                category=category,
                language=language,
            ),
            RawSearchResult(
                title=f"Industry Trends: Why {clean_q} Matters Today",
                url=f"https://industrywatch.io/reports/{slug}-trends",
                snippet=f"Exploring economic, ecological, and practical impact of {clean_q} in enterprise settings.",
                engine="mock-engine",
                original_rank=5,
                published_date="2026-03-05",
                category=category,
                language=language,
            ),
            RawSearchResult(
                title=f"Duplicate Tracker Test: {clean_q}",
                url=f"https://example.com/research/{slug}-guide?utm_source=twitter&utm_medium=social",
                snippet="Duplicate URL with tracking tags to verify normalizer.",
                engine="mock-engine",
                original_rank=6,
                published_date="2026-01-15",
                category=category,
                language=language,
            ),
        ]

        return sample_candidates[:limit]

    async def health_check(self) -> bool:
        return self.force_error != "unavailable"

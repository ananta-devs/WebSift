# ADR-0007: Search Provider Abstraction Layer

## Status
Accepted

## Context
WebSift v1.3.0 introduces topic research, requiring a mechanism to query the web for high-relevance URLs matching user topics. Different deployment environments have varied search integration requirements:
- Private self-hosted infrastructure (SearXNG) for privacy and zero marginal API fees.
- Commercial search APIs (Brave Search API) for cloud deployments without containerized SearXNG overhead.
- Deterministic offline mock fixtures for automated testing and continuous integration without live internet dependencies.

Tight coupling to a single search provider would limit deployability and introduce testing flakiness.

## Decision
We implement a provider-independent search adapter architecture:
1. Define an abstract base class `SearchProvider` specifying standardized asynchronous methods: `search()` and `health_check()`.
2. Standardize output into a strongly typed Pydantic schema: `RawSearchResult`.
3. Implement `SearXNGProvider` as the primary default adapter connecting to a private internal SearXNG JSON endpoint (`/search?format=json`).
4. Implement `BraveSearchProvider` as an optional secondary adapter requiring an explicit API key (`BRAVE_SEARCH_API_KEY`).
5. Implement `MockSearchProvider` for reproducible offline automated tests.
6. Manage provider selection via configuration setting `WEBSIFT_SEARCH_PROVIDER`.

## Consequences
- **Positive:** Modular and extensible; new search engines (e.g., DuckDuckGo, Bing, Google Custom Search) can be added without altering research orchestration; zero network dependencies in test environments; API keys remain strictly backend-only.
- **Negative:** Provider-specific search query nuances (e.g., varying freshness date syntax) must be normalized across adapters.

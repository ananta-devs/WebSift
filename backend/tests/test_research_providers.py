import httpx
import pytest

from app.research.search import (
    BraveSearchProvider,
    MockSearchProvider,
    SearchProviderAuthError,
    SearchProviderError,
    SearchProviderRateLimitError,
    SearchProviderTimeoutError,
    SearchProviderUnavailableError,
    SearXNGProvider,
    get_search_provider,
)


@pytest.mark.asyncio
async def test_mock_search_provider_default():
    provider = MockSearchProvider()
    assert await provider.health_check() is True

    results = await provider.search("Machine Learning in Healthcare", limit=5)
    assert len(results) == 5
    assert results[0].original_rank == 1
    assert "Healthcare" in results[0].title or "Machine Learning" in results[0].title
    assert results[0].url.startswith("https://")
    assert results[0].snippet != ""


@pytest.mark.asyncio
async def test_mock_search_provider_empty_query_rejected():
    provider = MockSearchProvider()
    with pytest.raises(SearchProviderError):
        await provider.search("")
    with pytest.raises(SearchProviderError):
        await provider.search("   ")


@pytest.mark.asyncio
async def test_mock_search_provider_unicode_query():
    provider = MockSearchProvider()
    results = await provider.search("কৃত্রিম বুদ্ধিমत्ता চিকিৎসা", limit=3)
    assert len(results) == 3
    assert results[0].original_rank == 1


@pytest.mark.asyncio
async def test_mock_search_provider_error_injections():
    # Rate limit
    p_rl = MockSearchProvider(force_error="rate_limit")
    with pytest.raises(SearchProviderRateLimitError):
        await p_rl.search("test")

    # Timeout
    p_to = MockSearchProvider(force_error="timeout")
    with pytest.raises(SearchProviderTimeoutError):
        await p_to.search("test")

    # Unavailable
    p_un = MockSearchProvider(force_error="unavailable")
    assert await p_un.health_check() is False
    with pytest.raises(SearchProviderUnavailableError):
        await p_un.search("test")

    # Auth
    p_auth = MockSearchProvider(force_error="auth")
    with pytest.raises(SearchProviderAuthError):
        await p_auth.search("test")

    # Malformed
    p_mal = MockSearchProvider(force_error="malformed")
    with pytest.raises(SearchProviderError):
        await p_mal.search("test")


@pytest.mark.asyncio
async def test_searxng_provider_request_building(monkeypatch):
    """Verifies SearXNG HTTP client request mapping and response parsing."""
    captured_request = {}

    def mock_handler(request: httpx.Request):
        captured_request["url"] = str(request.url)
        captured_request["params"] = dict(request.url.params)
        json_resp = {
            "query": "renewable energy",
            "number_of_results": 2,
            "results": [
                {
                    "title": "Renewable Energy Overview",
                    "url": "https://cleanenergy.org/overview",
                    "content": "Solar and wind power are expanding globally.",
                    "engine": "google",
                    "publishedDate": "2026-01-01",
                },
                {
                    "title": "Wind Turbine Advances",
                    "url": "https://windtech.com/turbines",
                    "content": "Offshore wind installations reached new records.",
                    "engine": "bing",
                    "publishedDate": "2026-02-01",
                },
            ],
        }
        return httpx.Response(200, json=json_resp)

    transport = httpx.MockTransport(mock_handler)
    provider = SearXNGProvider(base_url="http://searxng:8080")

    # Monkeypatch httpx.AsyncClient to use our mock transport
    orig_client = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        kwargs["transport"] = transport
        return orig_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client_factory)

    results = await provider.search(
        query="renewable energy",
        category="science",
        language="en",
        time_range="month",
        safesearch=2,
        limit=10,
    )

    assert len(results) == 2
    assert results[0].title == "Renewable Energy Overview"
    assert results[0].url == "https://cleanenergy.org/overview"
    assert results[0].engine == "google"
    assert results[0].original_rank == 1

    # Verify parameters sent
    params = captured_request["params"]
    assert params["q"] == "renewable energy"
    assert params["format"] == "json"
    assert params["categories"] == "science"
    assert params["time_range"] == "month"
    assert params["safesearch"] == "2"


@pytest.mark.asyncio
async def test_searxng_provider_rate_limit_and_errors(monkeypatch):
    def mock_429(request):
        return httpx.Response(429, text="Too Many Requests")

    transport = httpx.MockTransport(mock_429)
    orig_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: orig_client(*a, transport=transport, **kw))

    provider = SearXNGProvider(base_url="http://searxng:8080")
    with pytest.raises(SearchProviderRateLimitError):
        await provider.search("query")

    def mock_500(request):
        return httpx.Response(500, text="Internal Server Error")

    transport_500 = httpx.MockTransport(mock_500)
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: orig_client(*a, transport=transport_500, **kw))
    with pytest.raises(SearchProviderUnavailableError):
        await provider.search("query")


@pytest.mark.asyncio
async def test_brave_search_provider_mapping(monkeypatch):
    captured_headers = {}

    def mock_brave(request: httpx.Request):
        captured_headers.update(dict(request.headers))
        json_resp = {
            "web": {
                "results": [
                    {
                        "title": "Brave Search AI",
                        "url": "https://ai.example.com",
                        "description": "Artificial intelligence insights.",
                        "age": "2 days ago",
                    }
                ]
            }
        }
        return httpx.Response(200, json=json_resp)

    transport = httpx.MockTransport(mock_brave)
    orig_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda *a, **kw: orig_client(*a, transport=transport, **kw))

    brave = BraveSearchProvider(api_key="test-brave-key-secret")
    results = await brave.search("AI", limit=5)

    assert len(results) == 1
    assert results[0].title == "Brave Search AI"
    assert results[0].engine == "brave"
    assert captured_headers.get("x-subscription-token") == "test-brave-key-secret"


@pytest.mark.asyncio
async def test_brave_provider_auth_error_when_missing_key():
    brave = BraveSearchProvider(api_key=None)
    with pytest.raises(SearchProviderAuthError):
        await brave.search("test")


def test_search_provider_factory():
    searxng = get_search_provider("searxng")
    assert isinstance(searxng, SearXNGProvider)

    mock = get_search_provider("mock")
    assert isinstance(mock, MockSearchProvider)

    with pytest.raises(SearchProviderError):
        get_search_provider("unsupported_provider_xyz")


def test_env_var_alias_resolution(monkeypatch):
    """Verifies SEARXNG_BASE_URL and BRAVE_SEARCH_API_KEY without prefix are properly read."""
    from app.config import Settings
    monkeypatch.setenv("SEARXNG_BASE_URL", "http://searxng-env-test:8080")
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "brave-key-env-test")
    s = Settings()
    assert s.SEARXNG_BASE_URL == "http://searxng-env-test:8080"
    assert s.BRAVE_SEARCH_API_KEY == "brave-key-env-test"

# Topic Research — Search Provider Design

## 1. Provider-Agnostic Interface

The search layer is decoupled from specific search APIs through the `SearchProvider` abstract base class:

```python
class SearchProvider(ABC):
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
        """Queries the underlying search engine and returns normalized search candidates."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Verifies reachability and service health."""
        pass
```

## 2. Normalized Data Models

```python
class RawSearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    engine: str = "searxng"
    original_rank: int
    published_date: str | None = None
    category: str = "general"
```

## 3. SearXNG Primary Provider

### 3.1 Architecture & Deployment
SearXNG is deployed as an internal Docker service (`searxng`) accessible only across the internal bridge network (`internal-net`) on `http://searxng:8080`. SearXNG's port is **never exposed** on the host interface or publicly through Caddy.

### 3.2 Endpoint & Query Construction
- **Endpoint:** `GET {SEARXNG_BASE_URL}/search`
- **Mandatory parameters:**
  - `q`: URL-encoded query string
  - `format`: `json`
- **Optional mapped parameters:**
  - `categories`: mapped from user choice (`general`, `news`, `science`)
  - `language`: ISO-639-1 code (e.g., `en`, `de`, `auto`)
  - `time_range`: `day`, `week`, `month`, `year` (when supported by underlying engine)
  - `safesearch`: `0` (off), `1` (moderate), `2` (strict)
  - `pageno`: 1

### 3.3 Error & Resilience Handling
1. **HTTP 429 / Rate Limiting:** SearXNG or upstream rate limit triggers explicit `SearchProviderRateLimitError` and instructs the client to retry.
2. **Malformed JSON:** Safe JSON parsing with fallback and logging of truncated response diagnostics without leaking private query tokens.
3. **Engine Timeout:** Configurable 15-second request timeout (`httpx.Timeout(15.0)`).
4. **Partial Results:** SearXNG often returns partial engine results when individual backends fail; the adapter logs upstream engine warnings and returns all successfully retrieved candidates.

## 4. Brave Search API (Optional Secondary Provider)

### 4.1 Configuration
- Activated when `WEBSIFT_SEARCH_PROVIDER=brave` and `BRAVE_SEARCH_API_KEY` is present.
- Endpoint: `https://api.search.brave.com/res/v1/web/search`
- Headers: `X-Subscription-Token: {BRAVE_SEARCH_API_KEY}`, `Accept: application/json`.
- Mapping:
  - `q`: query
  - `count`: requested candidate count (max 20)
  - `freshness`: mapped from `time_range` (`pd`, `pw`, `pm`, `py`)
  - `safesearch`: `off`, `moderate`, `strict`
- Strict cost control: Never fallback silently from SearXNG to paid Brave Search unless explicitly configured.

## 5. Mock Search Provider (Testing & Offline Development)

A deterministic provider configured for automated tests and offline CI runs. Returns pre-baked high-quality search result sets matching target search terms ("Machine Learning", "Climate Change", etc.) without initiating external network sockets.

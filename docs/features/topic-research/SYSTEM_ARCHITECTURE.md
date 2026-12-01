# Topic Research — System Architecture

## 1. High-Level Architectural Diagram

```
                 +-----------------------------------------+
                 |       WebSift UI (Next.js 14 App)       |
                 |  [Scrape URL View] | [Research View]    |
                 +--------------------+--------------------+
                                      |
                              (HTTP / SSE Stream)
                                      |
                                      v
                 +-----------------------------------------+
                 |            Reverse Proxy (Caddy)        |
                 |  /api/v1/jobs -> URL Scraper            |
                 |  /api/v1/research/jobs -> Research API  |
                 +--------------------+--------------------+
                                      |
                                      v
                 +-----------------------------------------+
                 |          FastAPI Backend Engine         |
                 +-----------------------------------------+
                    |                                  |
         (Workflow A: URL Scraper)          (Workflow B: Topic Research)
                    |                                  |
                    v                                  v
     [Existing Single Job Pipeline]      [Research Orchestrator Service]
                    |                     |        |            |
                    |                     v        |            v
                    |             [Search Adapter] |   [Evidence Extractor]
                    |             - SearXNG        |   - Deterministic Rank
                    |             - Brave API      |   - Citation Linker
                    |             - Mock Search    |   - Deduplication
                    |                     |        |
                    +---------------------+--------+
                                          |
                                          v
                         +---------------------------------+
                         |   Reused WebSift Core Engine    |
                         |   - SSRF / Pinned IP Transport  |
                         |   - RFC 9309 Robots Validation  |
                         |   - Static HTTPX Engine         |
                         |   - Playwright Egress Proxy     |
                         |   - BS4/lxml Extraction Engine  |
                         +---------------------------------+
                                          |
                                          v
                         +---------------------------------+
                         |   Persistence & Storage Layer   |
                         |   - SQLite (WAL Mode)           |
                         |   - Research Models / DB Cache  |
                         |   - Multi-Format Exporters      |
                         +---------------------------------+
```

## 2. Component Boundaries

### 2.1 Search Provider Layer (`backend/app/research/search/`)
- **Abstract Base:** `SearchProvider` defines `search(query, category, language, time_range, safesearch, limit) -> list[RawSearchResult]`.
- **SearXNG Provider:** Communicates via private HTTP JSON endpoint (`/search?format=json`). Bounded timeout, sanitized log outputs, error status mapping.
- **Brave Search Provider:** HTTPX client targeting Brave Web Search v1, guarded by backend `BRAVE_SEARCH_API_KEY`.
- **Mock Search Provider:** Configurable deterministic fixture provider for automated tests and offline development.
- **Provider Registry / Factory:** Resolves configured search engine dynamically via `WEBSIFT_SEARCH_PROVIDER`.

### 2.2 Discovery & URL Validation (`backend/app/research/discovery.py`)
- Sanitizes incoming query strings (whitespace collapsing, min/max length checks, Unicode preservation).
- Deduplicates raw provider hits based on normalized URLs (stripping tracking parameters like `utm_*`, default ports, anchor fragments).
- Applies destination safety checks through `validate_and_normalize_url()`.
- Implements publisher diversity selection to limit repetitive hostnames in the top scraping cohort.

### 2.3 Research Scraping Pipeline (`backend/app/research/pipeline.py`)
- Submits selected candidate URLs to a bounded async worker pool (`asyncio.Semaphore(2)` for static, `BrowserEngine` lock for Playwright).
- Executes RFC 9309 robots.txt checks. If disallowed, tags source as `ROBOTS_DISALLOWED` without scraping page body.
- Reuses `ScrapingEngineRouter` to fetch static content first, upgrading to Playwright Chromium only if SPA signatures are detected.
- Emits real-time SSE progress events for each candidate's transition (`PENDING`, `FETCHING`, `EXTRACTING`, `COMPLETED`, `FAILED`).

### 2.4 Evidence Extraction & Attribution (`backend/app/research/evidence.py`)
- Analyzes candidate text paragraphs.
- Evaluates lexical and token overlap relevance against the search topic.
- Ranks candidate passages and removes near-duplicate sentences.
- Assigns stable citation identifiers: `S1`, `S2`, `S3`, ... linked directly to the parent `ResearchSource` record.

### 2.5 Job Management & SSE (`backend/app/research/service.py`)
- Bounded async job queue prevents system overload.
- Crash recovery on startup marks in-flight research jobs as `INTERRUPTED_BY_RESTART`.
- SSE multiplexer allows client reconnection and real-time step streaming.

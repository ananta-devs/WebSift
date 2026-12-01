# Topic Research — Testing Strategy

## 1. Testing Pyramid

To ensure production reliability without external internet dependencies during continuous integration, WebSift employs a multi-tiered automated test suite:

1. **Unit Tests (Fast, Isolated):**
   - Query sanitization and validation.
   - URL normalization and tracking parameter pruning.
   - Publisher domain diversity selection.
   - Text paragraph evidence extraction and relevance ranking.
   - Source ID citation mapping.
2. **Provider Adapter Tests (Mocked Sockets):**
   - SearXNG adapter HTTP response parsing, error mapping (429, timeout, malformed JSON).
   - Brave Search API adapter header validation and field translation.
   - MockSearchProvider verification.
3. **Pipeline & Scraping Integration Tests (Controlled Local HTTP Fixtures):**
   - Static fetch vs Playwright detection for discovered candidates.
   - RFC 9309 robots.txt disallow handling (verifying graceful partial completion without full job abort).
   - SSRF attempt injection via fake search candidate URLs (verifying immediate blocking).
4. **Exporter Verification Tests:**
   - Generation and syntactic validation of all 8 export formats (JSON, CSV, XLSX, PDF, TXT, Markdown, HTML, ZIP).
   - Verification of citation reference preservation (`[S1]`, `[S2]`) in markdown, text, PDF, and spreadsheets.
5. **Frontend Component & Workflow Tests (Vitest + Testing Library):**
   - Workflow tab switching (URL Scraper <-> Topic Research).
   - Topic input submission and SSE progress event binding.
   - Citation click navigation to corresponding source card.
   - Filter controls (category, language, freshness, source limit).
6. **End-to-End Workflow Verification:**
   - Automated end-to-end simulation from query input to completed dashboard, source exploration, citation validation, and export downloads.

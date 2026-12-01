# Topic Research — Feature Changelog

## [1.3.0] - 2026-11-23

### Added
- **Workflow B (Topic Research):**
  - Search discovery engine querying self-hosted SearXNG and optional Brave Search API.
  - Dedicated `SearchProvider` interface with adapters for SearXNG, Brave, and offline Mock provider.
  - URL normalization and deduplication service stripping tracking tags (`utm_*`, `gclid`) and redundant ports.
  - Multi-source bounded scraper executing up to 12 selected sources concurrently while honoring RFC 9309 robots.txt policies.
  - Deterministic evidence passage extraction engine scoring paragraph relevance and assigning stable citation identifiers (`S1`, `S2`, ...).
  - Four new database entities: `ResearchJob`, `SearchCandidate`, `ResearchSource`, and `EvidencePassage`.
  - Comprehensive REST API endpoints at `/api/v1/research/jobs` including Server-Sent Events (SSE) streaming.
  - Frontend Topic Research interface with workflow switcher, search configuration filters, real-time progress tracker, and multi-tab results dashboard.
  - Research export support across 8 formats: JSON, CSV, XLSX, PDF, TXT, Markdown, HTML, and ZIP.
- **Architectural Decision Records:**
  - `ADR-0007`: Search Provider Abstraction Layer.
  - `ADR-0008`: Source Attribution & Extractive Evidence Architecture.

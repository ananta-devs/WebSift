# Changelog

All notable changes to the WebSift platform will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.3.0] - 2026-11-23

### Added
- **Workflow B (Topic Research & Source Discovery):**
  - Integrated provider-independent search integration layer (`SearchProvider`) with adapters for self-hosted SearXNG (`/search?format=json`), optional Brave Search API (`api.search.brave.com`), and an offline deterministic mock provider for CI testing.
  - Search discovery engine (`app.research.discovery`) supporting Unicode queries, query length validation, URL normalization, tracking parameter stripping (`utm_*`, `gclid`), and publisher diversity controls.
  - Comprehensive destination safety: Evaluates every discovered candidate URL against SSRF boundaries, blacklisting private subnets and link-local cloud metadata endpoints prior to network fetching.
  - Multi-source bounded scraper (`app.research.pipeline`) reusing static and browser engines with RFC 9309 robots.txt compliance. Blocked sources are preserved as `robots_disallowed` without fetching protected content.
  - Deterministic extractive evidence engine (`app.research.evidence`) scoring paragraph relevance against research topics and assigning immutable citation identifiers (`S1`, `S2`, ...).
  - Database schema extension: Four relational models (`ResearchJob`, `ResearchJobEvent`, `SearchCandidate`, `ResearchSource`, `EvidencePassage`) with cascade deletion and periodic TTL cleanup.
  - REST & SSE API endpoints at `/api/v1/research/jobs` for job creation, progress streaming, result retrieval, source inspection, and deletion.
  - Frontend Topic Research interface: Workflow switcher (`Scrape URL | Research Topic`), topic hero input with suggestions and collapsible filters, live SSE progress component, and multi-tab research dashboard (Findings, Sources, Extracted Data, Candidates, Bibliography).
  - Multi-format research exports: Full support for JSON, CSV, XLSX, PDF, TXT, Markdown, HTML, and ZIP with citation preservation and formula injection defense.
  - Docker Compose integration: Added `searxng` (with `searxng/settings.yml` enabling JSON API) and `valkey` cache to the internal bridge network with zero public port exposure.
  - Test suites: 25 new backend pytest tests (144 total passing) and 5 new frontend Vitest tests (21 total passing) covering all search, discovery, evidence, API, export, and E2E workflows.

## [1.2.1] - 2026-11-23

### Deployment & Release Hardening
- **Live Docker Daemon Verification:** Successfully built and deployed all three application tiers (`websift-backend`, `websift-frontend`, `websift-proxy`) against live Docker Desktop Engine 29.9.3 / Compose v5.7.1.
- **Container Health Checks & Reliability:** Verified backend healthcheck (`curl -f http://localhost:8000/health`) with automated startup dependency gating in Caddy reverse proxy.
- **Strict Outbound Egress Port Policy:** Hardened `ALLOWED_OUTBOUND_PORTS` to default strictly to ports 80 and 443 across both static scraper and headless browser egress proxy. Non-standard ports (8080, 8443, 8000, 3000) are blocked by default and require explicit administrative configuration via `WEBSIFT_ALLOWED_OUTBOUND_PORTS`.
- **Single-Worker Uvicorn Policy:** Enforced `WEBSIFT_WORKERS=1` in production container definitions and settings to ensure globally consistent in-memory sliding-window rate limiting and concurrency tracking.
- **Volume & Storage Path Resolution:** Updated Docker volumes to persist database and export files at `/app/data` with non-root ownership (`appuser:appuser`, uid 10001), preventing directory creation permission errors during container startup.
- **Frontend Standalone Docker Build:** Created `frontend/public/.gitkeep` to prevent multi-stage Docker build failures when copying static asset directories.
- **Clean Process Recovery Verification:** Validated that active/in-flight jobs interrupted during unexpected container restarts or daemon halts are detected on startup and cleanly transitioned to `failed` with code `INTERRUPTED_BY_SHUTDOWN`.
- **Live Egress Proxy & Playwright Validation:** Verified live headless Chromium execution inside the backend container routing navigation traffic through the local egress proxy server with DNS pinning and WebRTC UDP leakage protection.
- **Regression Suite:** Expanded test suite to 119 backend passing tests and 16 frontend passing tests.

## [1.2.0] - 2026-11-23

### Fixed & Hardened (Review Round)
- **Settings Environment Variable Parsing:** Fixed crash when passing comma-separated strings to `TRUSTED_PROXIES`, `ALLOW_ORIGINS`, and `ALLOWED_OUTBOUND_PORTS` in `.env` / Docker by adding Pydantic field validators with dual string/list union types.
- **CIDR Trusted Proxy Matching:** Upgraded `IPRateLimiter.is_trusted_proxy` to evaluate CIDR subnets (e.g., `172.16.0.0/12`), preventing internal container IPs behind Caddy from being treated as untrusted.
- **Anti-Spoofing & X-Real-IP:** Prioritized upstream proxy's verified `X-Real-IP` and updated Caddyfile with `header_up X-Real-IP {remote_host}`.
- **Per-Domain Concurrency Enforcement:** Enforced `MAX_CONCURRENT_PER_DOMAIN` limits in `IPRateLimiter.acquire_job_slot_by_ip`, blocking flood submissions to a single target domain with `HTTP 429`.
- **Egress Proxy IPv6 Bracket Target Parsing:** Added support for bracketed IPv6 hosts (e.g., `[::1]:443`, `[2001:db8::1]:8443`) in CONNECT tunneling, ensuring SSRF checks evaluate bracketed literals accurately.
- **HTTP Forward Keep-Alive Prevention:** Replaced client keep-alive headers with explicit `Connection: close` in `_handle_http_forward` to prevent socket hangs during proxying.
- **SQLite Naive vs. Aware Datetime Comparison:** Introduced `is_expired()` helper to resolve `TypeError: can't compare offset-naive and offset-aware datetimes` between SQLite datetime values and `datetime.now(UTC)`.
- **Expired Job Result Rejection:** Configured `HTTP 410 Gone` when querying or downloading results for jobs whose TTL expiration has elapsed.
- **SSE Reconnection State Synchronization:** Implemented immediate state delivery upon client connection/reconnection to running or finished jobs to avoid UI silence and race conditions.
- **Reverse Proxy Health Route:** Exposed `/health`, `/api/health`, and `/api/v1/health` on FastAPI, allowing health checks to succeed seamlessly both directly and through Caddy.

### Added
- **Browser Network Isolation Proxy (Phase 1):** Implemented `EgressProxyServer`, an asynchronous DNS-aware outbound forward proxy. All Chromium HTTP and HTTPS CONNECT requests are validated against comprehensive IPv4/IPv6 denylists and restricted ports, with sockets directly connecting to validated pinned IPs to prevent DNS rebinding (TOCTOU).
- **Chromium Egress Hardening Flags:** Enforced `--proxy-server`, `--proxy-bypass-list=<-loopback>`, `--disable-features=WebRtcHideLocalIpsWithMdns`, `--force-webrtc-ip-handling-policy=disable_non_proxied_udp`, and `--disable-direct-sockets`.
- **IP-Based Rate Limiting (Phase 2):** Implemented sliding-window rate limiting for general traffic, job creation, and file exports, returning `HTTP 429` and standard `Retry-After` headers. Added anti-spoofing logic that strictly ignores `X-Forwarded-For` from untrusted upstream hosts.
- **Reverse Proxy Architecture (Phase 3):** Integrated Caddy as the single public entry point (`:80`). Routes `/api/*` to FastAPI and `/*` to Next.js on an internal Docker bridge network without exposing raw container ports. Configured unbuffered reverse proxying (`flush_interval -1`) for SSE progress streams.
- **SQLite Concurrency & WAL Mode (Phase 4):** Configured SQLite Write-Ahead Logging (`PRAGMA journal_mode=WAL;`), `synchronous=NORMAL`, and a `10,000ms` busy timeout, enabling simultaneous reads and writes exceeding 250 transactions/sec without locking errors.
- **Bounded Worker Queue & Crash Recovery (Phase 5):** Added bounded `asyncio.Queue` with dedicated worker pool (`MAX_CONCURRENT_WORKERS=3`). On process restart, stuck active jobs are automatically transitioned to `failed` with code `INTERRUPTED_BY_RESTART`. Added graceful shutdown lifecycle draining.
- **End-to-End Test Suite (Phase 6):** Added `test_full_workflow_e2e.py` covering the complete 21-step user workflow from submission to export verification, alongside 11 negative and edge-case tests.
- **Performance Benchmarks & Pagination (Phase 7):** Verified 10 MB static body size cap, validated large dataset stress tests (1,000 links, 200 images, 20 tables), and added client-side pagination to the frontend dashboard. Recorded real heap and duration metrics.

## [1.1.0] - 2026-11-22

### Fixed & Enhanced
- **Database & Test Portability:** Anchored SQLite database and export directories to backend absolute path, eliminating working-directory sensitivity when running test suites.
- **Automated Test Initialization:** Added session-scoped pytest `conftest.py` fixture guaranteeing table creation across all test environments.
- **Real-Time Progress Streaming:** Resolved browser SSE event dropping by registering explicit `progress` event listeners in `LiveProgress.tsx`.
- **Error Classification:** Created `RobotsDisallowedError` and `ROBOTS_DISALLOWED` error status, separating robots.txt policy decisions from network-level SSRF blocks.
- **Resource Protection:** Added pre-download `Content-Length` header check and real-time chunk monitoring in `StaticEngine` to prevent memory exhaustion on oversized payloads.
- **Link & Text Extraction Completeness:** Added `link_type` (`internal`, `external`, `mailto`, `tel`, `anchor`, `javascript`) to Link extractor and `list_items` / `article_content` to Text extractor.
- **Sanitizer Hardening:** Added explicit `<base>` tag stripping and purged `vbscript:` and non-image `data:` URIs in `sanitize_html`.
- **Design System & Light Theme:** Implemented comprehensive light theme styling via design token remapping, enabling full light/dark theme contrast across cards, tables, and buttons.
- **Spreadsheet Usability:** Added UTF-8 Byte Order Mark (BOM) to all CSV exports ensuring seamless rendering of non-ASCII text in Microsoft Excel, and added `paragraphs.csv` dataset.
- **Frontend Test Suite:** Created 16 automated Vitest component and integration tests verifying URL validation, mode selection, SSE events, result tabs, filtering, and theme switching.

## [1.0.0] - 2026-11-22

### Added
- **Phase 0:** Complete architectural documentation, threat modeling, API specifications, and data schemas in `/docs`.
- **Phase 1:** FastAPI backend server setup with SQLAlchemy ORM and Next.js 15 App router frontend with Tailwind CSS.
- **Phase 2:** Multi-tier Anti-SSRF network layer with DNS pre-resolution, comprehensive IPv4/IPv6 denylists, `PinnedIPAsyncTransport` mitigating DNS rebinding (TOCTOU), and per-hop redirect security.
- **Phase 2:** RFC 9309 compliant `RobotsChecker` with in-memory TTL caching and safe fetching.
- **Phase 3:** Modular extraction pipeline for 8 distinct datasets:
  - Page Information (metadata, language, HTTP status, canonical, timings).
  - Main Text (boilerplate pruning, paragraph separation, word/char metrics).
  - Headings (H1-H6 sequential hierarchy).
  - Discovered Links (internal vs. external classification, rel, target, absolute resolution).
  - Images (dimensions, alt, title, loading, and responsive srcset parsing).
  - Tables (captions, 2D row/cell matrices, normalized column spans).
  - Metadata (Standard, OpenGraph, Twitter Cards, robots directives).
  - Structured Data (JSON-LD and Schema.org parsed blocks).
- **Phase 4:** Headless Chromium rendering via Playwright with isolated browser contexts, subresource SSRF filtering, media aborting, and automatic SPA heuristic detection.
- **Phase 5:** Exporters for JSON, multi-sheet XLSX (OpenPyXL), PDF reports (ReportLab), CSV bundles, Markdown, plain text, sanitized HTML, and full ZIP archives, featuring spreadsheet formula injection protection.
- **Phase 6:** Modern, responsive Next.js dashboard featuring:
  - Focused Hero URL input with paste/clear buttons and mode selection.
  - Real-time Server-Sent Events (SSE) progress stepper.
  - Multi-tab data explorer with instant search, filtering, and copy actions.
  - One-click ZIP download and individual format exports.
  - Persistent job history and result deletion.
- **Phase 7:** Docker Compose deployment configuration with multi-stage Next.js and unprivileged Python containers.
- **Phase 7:** 75 automated unit, security, and controlled fixture tests covering all 8 specified fixture web pages.

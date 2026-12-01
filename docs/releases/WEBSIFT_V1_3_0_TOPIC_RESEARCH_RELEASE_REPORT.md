# WebSift v1.3.0 — Topic Research & Source-Based Web Discovery Release Report

## 1. Executive Summary

WebSift v1.3.0 introduces a major evolutionary extension to the platform: **Topic Research & Source-Based Web Discovery (Workflow B)**, alongside the existing high-fidelity URL scraping engine (Workflow A). 

Users can now enter broad topics, phrases, technical keywords, or research questions (e.g., *"Machine Learning in Healthcare"*, *"Green Computing in Data Centers"*, *"Quantum Computing Breakthroughs"*). WebSift discovers candidate webpages through a privately configured search provider (self-hosted SearXNG by default, optional Brave Search API), normalizes and deduplicates result URLs, enforces strict SSRF protections, scrapes the original webpages concurrently with bounded resource limits, deterministically scores paragraph relevance, and outputs source-attributed findings tagged with immutable citation identifiers (`[S1]`, `[S2]`, ...). Complete research packages are exportable across 8 verified formats: JSON, CSV, XLSX, PDF, TXT, Markdown, HTML, and ZIP.

---

## 2. Implemented Subsystems & Architecture

### 2.1 Workflow Separation
- **Workflow A (URL Scraping):** Operates without any breaking changes. Submissions via `POST /api/v1/jobs` scrape individual URLs.
- **Workflow B (Topic Research):** Dedicated pipeline orchestrating web discovery, candidate deduplication, publisher diversity, bounded multi-source scraping, evidence scoring, and citation generation via `POST /api/v1/research/jobs`.

### 2.2 Search Provider Integration
- **Abstract Adapter Interface:** Defined in `app.research.search.base.SearchProvider` returning normalized `RawSearchResult` records.
- **Primary Provider (SearXNG):** Integrates via private HTTP JSON endpoint (`/search?format=json`). Bounded 15s timeout, category mapping, language filters, and rate-limit handling.
- **Optional Provider (Brave Search API):** Integrated via HTTPX with `BRAVE_SEARCH_API_KEY`.
- **Mock Search Provider:** Offline deterministic test double generating reproducible result sets without external internet sockets.

### 2.3 URL Normalization & Source Validation
- Strips URL fragments (`#...`), default ports (`:80`, `:443`), and analytics tracking tags (`utm_*`, `gclid`, `fbclid`, `msclkid`, etc.).
- Enforces publisher diversity (maximum 3 sources per domain in top scraping cohort).
- Every discovered URL is evaluated against RFC 1918, RFC 3927 link-local, loopback, IPv4-mapped IPv6, and cloud metadata (`169.254.169.254`) before network requests.

### 2.4 Research Scraping Pipeline
- Reuses existing `StaticEngine` (with `PinnedIPAsyncTransport`) and `BrowserEngine` (Chromium running behind `EgressProxyServer`).
- Bounded concurrency: static semaphore (2), browser semaphore (1).
- RFC 9309 compliance: Disallowed sources are recorded as `robots_disallowed` without fetching protected page bodies, preserving candidate metadata.

### 2.5 Deterministic Evidence Extraction & Citations
- Extracts discrete paragraphs from scraped pages.
- Calculates lexical and term-overlap relevance against topic query (normalized score 0.0 to 1.0).
- Prunes redundant passages via Jaccard sentence deduplication (0.75 threshold).
- Assigns stable citation identifiers: `S1`, `S2`, ... tied to verified sources.

---

## 3. Database Schema Changes

Four new relational entities added to SQLite/PostgreSQL schema with cascade deletion:
1. `research_jobs`: Tracks query, status, provider, metrics, and serialized result.
2. `research_job_events`: Persists stage transitions for SSE replay.
3. `search_candidates`: Stores all discovered results from search provider.
4. `research_sources`: Tracks selected scraped sources, HTTP status, and robots decision.
5. `evidence_passages`: Stores extracted passages with relevance scores and section headings.

---

## 4. API Endpoints

Base Prefix: `/api/v1/research`

- `POST /jobs` — Enqueues new research job.
- `GET /jobs` — Lists recent research jobs.
- `GET /jobs/{id}` — Job status and metrics.
- `GET /jobs/{id}/events` — Live SSE event stream.
- `GET /jobs/{id}/result` — Normalized research payload.
- `GET /jobs/{id}/sources` — List of sources.
- `GET /jobs/{id}/sources/{source_id}` — Single source extraction details.
- `GET /jobs/{id}/download/{format}` — Export in 8 formats (JSON, CSV, XLSX, PDF, TXT, MD, HTML, ZIP).
- `DELETE /jobs/{id}` — Deletes job and associated records.

---

## 5. Verification & Test Execution Record

### 5.1 Backend Pytest Suite
- **Total Tests:** 145 passed (119 existing regression tests + 26 topic research tests).
- **Execution Time:** ~17.1s.
- **Coverage Areas:**
  - `test_research_providers.py`: 10 tests (Mock provider, error injections, SearXNG request mapping, Brave mapping, provider factory, environment variable alias resolution).
  - `test_research_discovery.py`: 4 tests (Query validation, URL normalization, candidate deduplication, SSRF blocking, domain diversity).
  - `test_research_evidence.py`: 2 tests (Paragraph relevance scoring, evidence extraction, citation assignment).
  - `test_research_exporters.py`: 6 tests (JSON, CSV, XLSX with 5 required worksheets, PDF, TXT/MD/HTML, ZIP, formula sanitization).
  - `test_research_pipeline_and_api.py`: 3 tests (Multi-source scraper, robots compliance, API endpoints).
  - `test_research_e2e_workflow.py`: 1 test (Complete 17-step end-to-end integration workflow).

### 5.2 Frontend Vitest Suite
- **Total Tests:** 21 passed (16 existing regression tests + 5 new research component tests).
- **Execution Time:** ~2.8s.
- **Coverage Areas:**
  - `hero_validation.test.tsx`: URL scraper validation tests.
  - `progress_sse.test.tsx`: Scraping progress SSE stream tests.
  - `dashboard_tabs.test.tsx`: Scraping results tabs tests.
  - `theme_header.test.tsx`: Theme toggling and header branding tests.
  - `research_components.test.tsx`: ResearchHero query validation, suggestions, ResearchDashboard tabs, and citation links.

---

## 6. Security & Threat Modeling Audit

1. **SSRF Guard:** Discovered candidate URLs pass through `validate_and_normalize_url()` and `PinnedIPAsyncTransport`. Private IP blocks and link-local cloud metadata addresses are immediately rejected.
2. **Browser Isolation:** Playwright headless Chromium runs with `--proxy-server` pointing exclusively to `EgressProxyServer`. Direct sockets and WebRTC disabled.
3. **Stored XSS Protection:** Discovered snippets, titles, and extracted HTML are sanitized via Bleach and escaped in the Next.js UI.
4. **Formula Injection:** Excel and CSV exports sanitize cells beginning with `=`, `+`, `-`, or `@`.
5. **API Key Confidentiality:** `BRAVE_SEARCH_API_KEY` and SearXNG secret tokens remain backend-only environment variables.

---

## 7. Configuration & Deployment Instructions

### 7.1 Docker Compose Deployment (Recommended)
1. Clone the repository and copy configuration:
   ```bash
   cp .env.example .env
   ```
2. Start the full container stack (Caddy, Backend, Frontend, SearXNG, Valkey):
   ```bash
   docker compose up -d
   ```
3. Open `http://localhost` (or port 80/3000 through Caddy).

### 7.2 Local Development Setup
- **Backend:**
  ```bash
  cd backend
  .\.venv\Scripts\activate
  uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
  ```
- **Frontend:**
  ```bash
  cd frontend
  npm install
  npm run dev
  ```

---

## 8. Known Limitations

- **Extractive Scope:** Findings are deterministic excerpts rather than synthetic abstractive summaries.
- **Search Provider Quotas:** Third-party upstream engines queried by SearXNG or Brave Search API are subject to external rate limits.
- **Laptop Memory Boundaries:** Up to 12 sources may be selected per topic research run to maintain sub-16 GB RAM developer laptop safety.

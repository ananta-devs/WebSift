# Topic Research — Product Requirements Document (PRD)

## 1. Executive Summary & Objective

WebSift v1.2.0 is an established, high-fidelity URL scraping engine that accepts a specific webpage URL, fetches its static or client-rendered HTML, extracts structured datasets (text, headings, links, images, tables, metadata), and provides multi-format exports.

WebSift v1.3.0 introduces a new primary capability: **Topic Research & Source-Based Web Discovery** (Workflow B). Rather than requiring the user to know the exact URL of an article or document ahead of time, the user supplies a topic, keyword, technical inquiry, or research question. The platform automatically:
1. Queries an integrated, privately hosted search provider (SearXNG by default, with optional Brave Search API).
2. Discovers, normalizes, and deduplicates search candidate URLs.
3. Applies strict SSRF and destination security validations.
4. Concurrently fetches and scrapes the selected webpages using existing WebSift static and Playwright engines.
5. Deterministically extracts relevant text evidence passages.
6. Associates each piece of evidence with immutable source identifiers (`[S1]`, `[S2]`, ...).
7. Renders an interactive research dashboard and provides 8 export formats preserving full citation attribution.

## 2. Core Workflows

WebSift v1.3.0 cleanly separates two operational workflows:
- **Workflow A (URL Scraping):** Unchanged from v1.2.x. Direct single-page scraping by exact URL with existing API routes (`/api/v1/jobs*`) and UI components.
- **Workflow B (Topic Research):** Dedicated pipeline orchestrating web discovery, multi-source scraping, evidence extraction, citation tracking, and comprehensive research reporting (`/api/v1/research/jobs*`).

## 3. Detailed User Experience & Steps

1. **Query Entry:** The user switches to the "Research Topic" workflow on the WebSift home screen and inputs a query (e.g., "Machine Learning in Healthcare", "Renewable Energy Developments", "React vs Next.js").
2. **Configuration Filters:**
   - Category: General Web, News, Science/Academic.
   - Language: Provider-supported ISO-639-1 code (e.g., `all`, `en`, `de`, `fr`, `hi`).
   - Freshness: Any time, Past day, Past week, Past month, Past year.
   - Safe Search: Off, Moderate, Strict.
   - Maximum Sources to Scrape: 1 to 12 (default 8; discovery candidates up to 20).
   - Scraping Engine Mode: Auto, Static, Playwright.
3. **Live Progress:** Real-time Server-Sent Events (SSE) stream the operational phases:
   - Query validation & search engine querying
   - Discovered candidate deduplication & ranking
   - SSRF validation & robots.txt compliance checks
   - Individual source fetching & rendering (concurrency limited)
   - Evidence passage extraction & scoring
   - Research compilation & report generation
4. **Results Exploration:**
   - **Overview:** High-level metrics (candidates discovered, sources scraped vs failed/restricted, evidence count).
   - **Findings:** Extractive topic findings tagged with clickable source chips `[S1]`, `[S2]`.
   - **Sources:** Comprehensive cards detailing page title, original URL, domain, snippet, publication date, scraping status, and direct link to inspect the page's extracted tables, text, and headings.
   - **Search Results:** Discovered candidate index displaying engine rankings and search snippets distinct from full scraped text.
   - **References:** Academic-style bibliography linking directly to external target pages.
5. **Multi-Format Downloads:** Complete research report downloadable in JSON, CSV, XLSX, PDF, TXT, Markdown, HTML, and ZIP.

## 4. Key Constraints & Non-Goals

- **No Hallucinated Claims:** Extracted evidence must be derived directly from source content. No commercial generative LLM calls or unsupported synthetic claims.
- **No Snippet Confusion:** A search snippet must never be presented as full page extraction. Clear visual and programmatic distinction between "Discovered Only", "Scraped Successfully", and "Restricted/Failed".
- **Strict Network Isolation:** Every discovered URL is untrusted input subjected to DNS re-resolution, IP pinning, private subnet blacklisting, and egress proxying.
- **Resource Discipline:** Memory and CPU limits sized for a standard 16 GB RAM developer laptop. Concurrency bounded (static 2, browser 1, max scraped sources 12).

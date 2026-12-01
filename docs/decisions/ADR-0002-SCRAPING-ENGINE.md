# ADR-0002: Hybrid Scraping Engine and Engine Selection Heuristics

## Status
Accepted

## Context
Web pages in the wild fall into two categories:
1. Server-rendered or static HTML pages (blogs, news, documentation, ecommerce catalogs).
2. Client-rendered Single Page Applications (React, Vue, Angular, Svelte) where initial HTML is essentially an empty container (`<div id="root"></div>`) hydrated via JavaScript.

Launching a headless browser for every request is resource-intensive (consuming 100-300MB RAM and 2-5s per page). Conversely, relying solely on static HTTP parsing fails completely on client-side rendered websites.

## Decision
We implement a **Hybrid Scraping Architecture** with three operating modes:
1. **Static HTML Only:** Directly invokes Engine A (HTTPX) and skips headless Chromium entirely.
2. **JavaScript Rendered:** Directly invokes Engine B (Playwright Chromium) with subresource filtering.
3. **Automatic Mode (Default):**
   - Step 1: Executes Engine A (HTTPX) first.
   - Step 2: Evaluates the parsed DOM against SPA heuristic rules:
     - Main extracted body text < 200 characters AND document has `<script>` tags.
     - Presence of empty hydration mount elements (e.g. `id="root"`, `id="app"`, `id="__next"`) with near-zero textual children.
     - Presence of explicit `<noscript>` elements requiring JavaScript.
   - Step 3: If heuristic triggers, automatically upgrade and dispatch the request to Engine B (Playwright Chromium).
   - Step 4: If heuristic does not trigger, finalize the result from Engine A.

## Consequences
- **Positive:** Over 70-80% of typical websites can be scraped within ~500ms using minimal memory, while SPAs are rendered accurately when needed.
- **Negative:** For genuine SPAs in Automatic mode, the initial static fetch takes a brief extra round-trip (~200ms) before Chromium is invoked. This trade-off is well worth the massive resource savings on static websites.

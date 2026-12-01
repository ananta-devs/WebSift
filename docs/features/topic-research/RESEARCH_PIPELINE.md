# Topic Research — Research Pipeline Specification

## 1. Pipeline Stages Overview

The Topic Research orchestrator processes every research query through seven discrete, observable phases:

```
[Phase 1: Validating]
       |
[Phase 2: Discovering] (Search Provider)
       |
[Phase 3: Deduplicating & Selecting] (URL Normalization & Diversity)
       |
[Phase 4: Validating Sources] (SSRF, Port Checks, Robots.txt)
       |
[Phase 5: Scraping Sources] (Static HTTPX / Playwright via Egress Proxy)
       |
[Phase 6: Extracting Evidence] (Relevance Scoring, Citation Assignment)
       |
[Phase 7: Compiling Results] (Persistence, Metrics, Ready for Export)
```

## 2. URL Normalization & Deduplication Details

Discovered URLs from web search providers often contain session identifiers, analytics tracking, anchor tags, and trailing slashes that cause redundant fetching.
1. **Scheme & Host Normalization:** Lowercases scheme and domain name, removes default ports (`:80`, `:443`).
2. **Fragment Removal:** Strips `#anchor` tags.
3. **Tracking Parameter Stripping:** Removes known telemetry parameters:
   - `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`
   - `gclid`, `fbclid`, `msclkid`, `ref`, `source`, `campaign`
4. **Trailing Slash Normalization:** Standardizes root domains and path slashes without altering query parameters.
5. **Publisher Diversity:** Ensures no single root domain consumes more than 3 source slots out of the top selected sources unless total candidate count is insufficient.

## 3. Concurrency & Resource Bounding

- **Static Scraping Concurrency:** Governed by `asyncio.Semaphore(2)`. Up to 2 pages fetched concurrently via `PinnedIPAsyncTransport`.
- **Browser Rendering Concurrency:** Strictly 1 at any time, reusing the singleton `BrowserEngine` lock to protect 16 GB laptop memory budgets.
- **Maximum Candidates Discovered:** Up to 20 results queried per provider search.
- **Maximum Selected Sources:** Configurable 1 to 12 (default 8).
- **Body Size Cap:** Reuses WebSift's 10 MB maximum response body safeguard.

## 4. Robots.txt Compliance Policy

In strict conformance with RFC 9309:
- If a discovered URL is blocked by its target host's `robots.txt`, WebSift **halts retrieval** for that source.
- The source record is saved with status `ROBOTS_DISALLOWED`.
- The provider's search snippet and original URL are preserved in the candidate list and bibliography.
- The pipeline does not fail; remaining eligible sources proceed uninterrupted.

## 5. Fault Tolerance & Partial Completion

Real-world web discovery encounters unreachable hosts, 404s, 403 bot blocks, and DNS failures.
- If at least 1 source is successfully scraped, the job transitions to `completed` or `completed_with_warnings`.
- Each source maintains its independent error code (`HTTP_403`, `HTTP_404`, `DNS_FAILURE`, `TIMEOUT`, `ROBOTS_DISALLOWED`).
- The job only transitions to `failed` if the initial search provider failed or 0 sources could be scraped and extracted.

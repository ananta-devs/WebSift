# WebSift Product Requirements Document (PRD)

## 1. Executive Summary
**WebSift** is a modern, production-grade, single-page hybrid web scraping platform. It enables non-technical and technical users alike to input any public URL, extract comprehensive and structured content (metadata, text, headings, links, images, tables, structured JSON-LD data), inspect the data via an intuitive, developer-focused interface, and export the findings into industry-standard formats (JSON, CSV, XLSX, PDF, Markdown, TXT, HTML, ZIP).

WebSift emphasizes **security-first network fetching** (strict SSRF prevention, DNS rebinding mitigation, RFC 9309 robots.txt compliance, response size caps), **resilient hybrid extraction** (fast static HTTP parsing with automated fallback to headless Playwright Chromium for JavaScript-rendered SPAs), and **data integrity** (formula injection defense in tabular exports, full sanitization of rendered HTML).

---

## 2. Target Audience & Core Use Cases
### 2.1 Target Users
- **Data Analysts & Researchers:** Gathering structured tabular data, textual corpus, and metadata from research portals, corporate blogs, and news sites.
- **Software Engineers & DevOps:** Inspecting page structures, debugging metadata (Open Graph / Twitter Cards / JSON-LD Schema), auditing outgoing links, and verifying robots.txt policies.
- **Content Creators & Marketers:** Extracting article copy, headers, and media assets without navigating technical DOM inspect tools.

### 2.2 Core Product Principles
1. **Zero Selector Burden:** The user never needs to write XPath, CSS selectors, or Python code. Extraction is automatic, semantic, and normalized.
2. **Single-Page Focus:** Release 1.0 strictly targets single-page scraping with high fidelity. Multi-page crawling and recursive spiders are deliberately excluded to guarantee bounded resource consumption and security control.
3. **Transparent Progress:** Real-time visibility into the scraping lifecycle via Server-Sent Events (SSE). No simulated progress bars.

---

## 3. Functional Requirements

### 3.1 Job Submission & URL Ingestion
- **FR-1.1:** System shall accept user-supplied URLs via a focused input bar supporting HTTP and HTTPS schemes.
- **FR-1.2:** System shall normalize URLs (trim whitespace, lowercase scheme/host, strip trailing fragments unless necessary for rendering).
- **FR-1.3:** System shall reject non-HTTP(S) schemes (`file://`, `ftp://`, `gopher://`, `data:`, `blob:`, `javascript:`, etc.) immediately at the validation boundary.
- **FR-1.4:** System shall provide user-selectable scraping modes:
  - `Automatic` (Default: Attempts static retrieval first; inspects payload for low text or single-page app triggers; conditionally falls back to Playwright Chromium).
  - `Static HTML Only` (Fast, lightweight HTTPX engine; skips Chromium).
  - `JavaScript Rendered` (Direct execution in headless Chromium context for complex client-rendered applications).

### 3.2 Security & Access Controls (Pre-fetch & In-flight)
- **FR-2.1 SSRF Validation:** Every host must be resolved via DNS, and all resolved IPv4 and IPv6 addresses must be validated against private, loopback, link-local, multicast, cloud metadata, and IPv4-mapped IPv6 ranges before any socket connection is attempted.
- **FR-2.2 DNS Rebinding Protection:** The socket connection must bind directly to the validated IP address, preventing Time-of-Check to Time-of-Use (TOCTOU) DNS rebinding attacks.
- **FR-2.3 Redirect Guard:** Every HTTP redirect hop (up to a configurable maximum of 5 hops) must undergo full URL normalization and SSRF IP validation prior to following the redirect.
- **FR-2.4 RFC 9309 Robots.txt Verification:** The system must fetch and parse `/robots.txt` using the defined `WebSiftBot` user-agent string. If the targeted path is disallowed, the job must halt with an informative policy explanation unless explicitly overridden by configuration (if permitted).
- **FR-2.5 Resource Bounds:** 
  - Connection timeout: 10s.
  - Overall fetch timeout: 30s.
  - Maximum response body size: 10 MB (streaming termination when exceeded).

### 3.3 Information Extraction Pipeline
The normalized extraction result must encompass eight discrete datasets:
1. **Page Information:** Requested URL, final redirected URL, domain, HTTP status code, page title, meta description, canonical link, declared language, fetch timestamp, scraping duration, engine utilized (`static` or `playwright`), robots.txt verdict, and non-fatal warnings.
2. **Text Extraction:** Semantic main readable content (cleaned of navigation menus, header/footer boilerplate, `<script>`, `<style>`, and `<svg>`), discrete paragraphs, blockquotes, and ordered/unordered list elements.
3. **Headings:** Complete list of `<h1>` through `<h6>` tags maintaining original document hierarchy, tag level, and text content.
4. **Links:** All anchor `<a href>` elements, including original href, fully resolved absolute URL, anchor text, `rel` attributes, `target`, and automatic internal vs. external classification based on domain.
5. **Images:** All `<img>` tags, containing source URL, resolved absolute URL, `alt` text, `title`, dimensions (`width`, `height`), `loading` strategy, and `srcset` variants.
6. **Tables:** All HTML `<table>` elements with table caption, column headers, structured row/cell matrices, and table index.
7. **Metadata:** Standard HTML `<meta>` tags, Open Graph (`og:*`), Twitter Card (`twitter:*`), canonical link directives, language, and robots directives.
8. **Structured Data:** Parsed JSON-LD (`application/ld+json`) blocks represented as valid JSON structures, Microdata, and Schema.org entities.

### 3.4 Live Monitoring & Job Lifecycle
- **FR-4.1:** Client receives an immutable `job_id` (UUIDv4) upon job submission.
- **FR-4.2:** Real-time job state transitions streamed via SSE (`/api/v1/jobs/{job_id}/events`):
  1. `VALIDATING_URL`
  2. `CHECKING_ROBOTS`
  3. `FETCHING_PAGE`
  4. `RENDERING_PAGE` (if JS engine chosen or triggered)
  5. `EXTRACTING_DATA`
  6. `NORMALIZING_RESULTS`
  7. `READY` / `FAILED`
- **FR-4.3:** Persistent job records stored in the SQLite database, with status, timestamps, extracted payload, and error diagnostics.
- **FR-4.4:** Deletion endpoint (`DELETE /api/v1/jobs/{job_id}`) permanently purging database records and associated export files.
- **FR-4.5:** Automatic background expiration (default: 24 hours TTL) to ensure bounded local disk usage.

### 3.5 Export & Download Capabilities
- **FR-5.1 Formats Supported:**
  - `JSON`: Complete normalized payload with pretty printing.
  - `CSV`: Individual datasets (`links.csv`, `images.csv`, `headings.csv`, `tables.csv`) or all datasets zipped.
  - `XLSX`: Comprehensive multi-worksheet workbook with styled headers and formula injection neutralization.
  - `PDF`: Formatted document report displaying summary, page info, headings outline, and main body text.
  - `TXT`: Clean, continuous readable text.
  - `Markdown`: Structured markdown document with title, metadata frontmatter, headings hierarchy, and body paragraphs.
  - `HTML`: Sanitized, standalone reader view.
  - `ZIP`: All formats aggregated in an uncompressed or standard deflate archive.
- **FR-5.2 Injection Neutralization:** Tabular exports (CSV/XLSX) must sanitize cells starting with formula trigger characters (`=`, `+`, `-`, `@`, `\t`, `\r`) by prepending a single quote `'`.

---

## 4. Non-Functional Requirements
- **Performance:** Static scraping response time under 1.5s for typical pages (< 1MB HTML). Headless rendering under 5.0s for standard SPAs.
- **Resource Limits:** Headless Chromium browser context concurrency capped at 1-2 concurrent contexts to prevent memory spikes on typical host machines (16 GB RAM).
- **Usability:** Developer-focused, uncluttered UI adhering to WCAG 2.1 AA accessibility standards, featuring dark and light modes with explicit toggle and system synchronization.
- **Platform Compatibility:** Clean execution on Windows 10/11 (PowerShell/CMD), Linux, and macOS environments, alongside production-ready Docker Compose orchestration.

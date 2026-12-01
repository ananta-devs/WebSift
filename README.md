# WebSift — Production-Quality Hybrid Web Scraping Platform

WebSift is an open-source, hybrid URL-based web scraping platform designed for data analysts, software engineers, and researchers. It enables users to input any public URL, automatically extract structured content (metadata, text, headings, links, images, tables, JSON-LD), inspect the results in a real-time developer-grade dashboard, and download datasets in multiple formats (JSON, CSV, XLSX, PDF, Markdown, TXT, HTML, ZIP).

---

## 🌟 Key Features

- **Hybrid Scraping Engine:**
  - **Engine A (Static HTTP):** Fast, async HTTP client (HTTPX) with pinned IP sockets and 10 MB payload guards.
  - **Engine B (Browser Rendering):** Headless Chromium (Playwright) isolated through an asynchronous DNS-aware forward proxy.
  - **Automatic Heuristic Mode:** Automatically falls back to Chromium when client-side rendering or SPA patterns are detected.
- **Enterprise-Grade Network Isolation (Anti-SSRF):**
  - Strict destination resolution with CIDR denylists for private LANs, loopbacks, link-local, multicast, and cloud metadata (`169.254.169.254`).
  - DNS Rebinding (TOCTOU) defense via connection-time IP pinning (`PinnedIPAsyncTransport` & `EgressProxyServer`).
  - Headless Chromium egress proxy enforcement with `--proxy-bypass-list=<-loopback>`, direct socket disabling, and WebRTC UDP leak lockdown.
  - Per-hop redirect inspection with a 5-hop safety ceiling.
  - RFC 9309 compliance checking `/robots.txt` before fetching.
- **Production Edge Architecture:**
  - Caddy reverse proxy serving as the single public entry point (`:80`).
  - Same-origin API routing (`/api/*`) preventing internal Docker hostnames from leaking to browser clients.
  - Zero-buffering reverse proxying for real-time Server-Sent Events (SSE).
- **Reliability & Rate Limiting:**
  - Sliding-window client rate limiting with anti-spoofing (`TRUSTED_PROXIES` validation).
  - SQLite Write-Ahead Logging (WAL mode) with a 10,000ms busy timeout (>250 txn/s concurrent throughput).
  - Bounded in-memory worker queue (`MAX_QUEUE_SIZE=50`) with startup crash recovery and graceful shutdown.
- **Normalized Data Extraction:**
  - **Page Info:** Status code, canonical URL, language, timings, headers, and warnings.
  - **Text:** Clean readable content stripped of boilerplate, navigation, and scripts.
  - **Headings:** Complete H1–H6 hierarchy preserving document order.
  - **Links:** Resolved absolute URLs, internal vs. external classification, rel, and target tags.
  - **Images:** Resolved URLs, alt text, title, dimensions, and responsive `srcset` candidates.
  - **Tables:** Structured 2D matrices preserving headers, rows, captions, and index.
  - **Metadata:** OpenGraph, Twitter Cards, canonical tags, and robots directives.
  - **Structured Data:** Parsed JSON-LD schemas and Schema.org entities.
- **Secure Multi-Format Exporters:**
  - Download as **JSON**, **CSV**, **XLSX** (multi-sheet Excel), **PDF** (formatted report), **Markdown**, **TXT**, **HTML** (reader view), and **ZIP**.
  - Built-in formula injection protection (escapes `=,+,-,@,\t,\r` with `'` in CSV/XLSX).
- **Modern Developer UI:**
  - Built with Next.js 15 App Router, React 19, TypeScript, and Tailwind CSS.
  - Real-time progress updates via Server-Sent Events (SSE).
  - Multi-tab explorer with search, filtering, client-side pagination, and light/dark theme toggle.

---

## 🏗️ Architecture

```
                              +---------------------------------------+
                              |         Browser / Client User         |
                              +-------------------+-------------------+
                                                  |
                                                  v :80
                              +---------------------------------------+
                              |         Caddy Reverse Proxy           |
                              |  - Public Ingress (Port 80)           |
                              |  - Unbuffered SSE (/progress, /events)|
                              |  - Same-Origin /api/* Routing         |
                              +---------+-------------------+---------+
                                        |                   |
                     / (Frontend)       |                   | /api/* (API Backend)
                                        v                   v
+---------------------------------------+   +---------------------------------------------------+
|       Next.js Web Frontend            |   |              FastAPI Backend Server               |
|  - App Router / React / TypeScript    |   |                                                   |
|  - Dashboard / Tabs / Filters / SSE   |   |  +--------------------+   +--------------------+  |
|  - Client-Side Pagination & Search    |   |  | /api/v1/jobs Router|   | IP Rate Limiter    |  |
+---------------------------------------+   |  | (REST API Endpoints|   | (Sliding Window,   |  |
                                            |  |  & SSE Stream)     |   |  Anti-Spoofing)    |  |
                                            |  +--------------------+   +--------------------+  |
                                            |             |                         |           |
                                            |             v                         v           |
                                            |  +---------------------------------------------+  |
                                            |  | Bounded Job Queue & Worker Pool (Lifecycle) |  |
                                            |  | - Crash Recovery on Startup                 |  |
                                            |  | - Graceful Shutdown Drain                   |  |
                                            |  +----------------------+----------------------+  |
                                            |                         |                         |
                                            |                         v                         |
                                            |       +-----------------------------------+       |
                                            |       |       Scraping Engine Router      |       |
                                            |       +-----------------+-----------------+       |
                                            |                         |                         |
                                            |     +-------------------+-------------------+     |
                                            |     |                                       |     |
                                            |     v                                       v     |
                                            |  +---------------------------+   +-------------+  |
                                            |  | Engine A: Static Scraper  |   | Engine B:   |  |
                                            |  | - Async HTTPX Client      |   | Headless    |  |
                                            |  | - Pinned IP Transport     |   | Chromium    |  |
                                            |  | - 10 MB Payload Guard     |   +------+------+  |
                                            |  +-------------+-------------+          |         |
                                            |                |                        v         |
                                            |                |       +-----------------------+  |
                                            |                |       | DNS-Aware Egress Proxy|  |
                                            |                |       | - Connection Pinning  |  |
                                            |                |       | - Port Egress Policy  |  |
                                            |                |       | - Route Interceptor   |  |
                                            |                |       +------------+----------+  |
                                            |                |                    |             |
                                            |                +----------+---------+             |
                                            |                           |                       |
                                            |                           v                       |
                                            |       +-----------------------------------+       |
                                            |       | Normalized Extraction Pipeline    |       |
                                            |       | - bs4 / lxml / Content Scrubber   |       |
                                            |       | - Tables / Links / Metadata       |       |
                                            |       | - JSON-LD Structured Data         |       |
                                            |       +-----------------+-----------------+       |
                                            |                         |                         |
                                            |                         v                         |
                                            |       +-----------------------------------+       |
                                            |       | Multi-Format Exporters (JSON, CSV,|       |
                                            |       | XLSX, PDF, MD, TXT, HTML, ZIP)    |       |
                                            |       +-----------------+-----------------+       |
                                            +-------------------------+-------------------------+
                                                                      |
                                             +------------------------+------------------------+
                                             |                                                 |
                                             v                                                 v
                            +---------------------------------+               +---------------------------------+
                            |      SQLite WAL Database        |               |      Temporary Disk Cache       |
                            | - WAL Mode & Busy Timeout 10s   |               | - Generated Export Artifacts    |
                            | - Non-blocking Concurrent Reads |               | - Auto-cleaned TTL Cache        |
                            +---------------------------------+               +---------------------------------+
```

---

## 🚀 Quick Start (Local Development)

### 1. Backend Setup
```bash
cd backend
.venv\Scripts\activate   # On Windows
# source .venv/bin/activate # On Linux/macOS
uv pip install -r requirements.txt
playwright install chromium
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Frontend accessible at `http://localhost:3000`.

---

## 🐳 Docker Production Deployment

WebSift is packaged with Docker Compose featuring three isolated tiers: Caddy reverse proxy, FastAPI backend (unprivileged `appuser`), and Next.js frontend (unprivileged `nextjs`).

```bash
# Build and run all services with Caddy reverse proxy
docker compose up -d --build

# Inspect running containers and health status
docker compose ps
```
WebSift is immediately accessible at `http://localhost` (or `http://localhost:3000`). All client requests communicate via same-origin relative URLs (`/api/v1/...`) without exposing internal Docker hostnames. Outbound egress is strictly restricted to ports 80 and 443 by default. Single-worker Uvicorn ensures in-process sliding-window rate limit consistency.

---

## 🧪 Automated Testing

### Run Backend Tests (119 tests)
```bash
cd backend
.\.venv\Scripts\pytest -v
```

### Run Frontend Tests (16 tests) & Typecheck
```bash
cd frontend
npm run test
npm run type-check
```

### Run Performance & Resource Benchmarks
```bash
cd backend
.\.venv\Scripts\pytest -s tests\test_performance_and_limits.py
```
Outputs real-time latency, peak Python heap consumption (MB), and SQLite WAL transaction throughput.

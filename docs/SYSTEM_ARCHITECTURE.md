# WebSift System Architecture

## 1. Architectural Overview

WebSift is architected as a hardened, decoupled, modular client-server web application with reverse proxy edge isolation:
1. **Edge Reverse Proxy Tier:** Caddy (Single ingress on `:80`, routing same-origin `/api/*` to FastAPI and `/*` to Next.js, with unbuffered SSE streaming).
2. **Frontend Presentation Tier:** Next.js (App Router, React 19, TypeScript, Tailwind CSS, shadcn/ui design tokens).
3. **Backend Application Tier:** FastAPI (Python 3.13, Pydantic v2, SQLAlchemy 2.0, HTTPX, BeautifulSoup4/lxml, Playwright headless Chromium with DNS Egress Proxy).
4. **Storage & Worker Tier:** SQLite in WAL mode with connection busy timeouts; bounded in-memory `asyncio.Queue` with dedicated worker pool and startup crash recovery.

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

## 2. Core Backend Subsystems

### 2.1 Safe Network Layer (Anti-SSRF & DNS Pinning)
The Safe Network Layer intercepts every external socket connection before any payload is transmitted:
1. **URL Validation & Normalization:** Checks scheme (`http`, `https`), canonicalizes hostname, strips fragments, rejects embedded credentials (`user:pass@host`).
2. **DNS Resolution & Filtering:** Queries local DNS resolver for both `A` and `AAAA` records. Every resolved address is evaluated against an extensive denylist:
   - Loopback (`127.0.0.0/8`, `::1`)
   - Private networks (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`)
   - Link-local (`169.254.0.0/16`, `fe80::/10`)
   - Cloud metadata IPs (`169.254.169.254`, `metadata.google.internal`)
   - Multicast (`224.0.0.0/4`, `ff00::/8`)
   - Broadcast (`255.255.255.255/32`)
   - Carrier-grade NAT (`100.64.0.0/10`)
   - IPv4-mapped IPv6 equivalents (`::ffff:127.0.0.1`, etc.)
3. **DNS Rebinding Mitigation via Pinned IP Transport:** HTTPX is configured with `PinnedIPAsyncTransport` utilizing `SafePinnedBackend`. Instead of allowing the underlying OS resolver to re-query the domain name during connection establishment, HTTPX connects directly to the pre-validated IP address while supplying the original hostname in the HTTP `Host` header and TLS SNI extension.
4. **Per-Hop Redirect Inspection:** Redirect responses (`301`, `302`, `303`, `307`, `308`) are intercepted. The redirect target `Location` header is evaluated as a brand new URL, resolving DNS and verifying IP safety before following the link. Up to 5 consecutive hops are permitted.
5. **RFC 9309 Robots Protocol Checking:** Prior to scraping, `robots.txt` is fetched from the origin server under the same safety constraints. The document is parsed according to RFC 9309 rules against the user agent `WebSiftBot/1.0`.

### 2.2 Browser Network Isolation (Egress Proxy Boundary)
Headless Chromium is isolated via an outbound network egress proxy:
1. **DNS-Aware Egress Forward Proxy (`EgressProxyServer`):** Chromium connects exclusively through an asynchronous local forward proxy. All HTTP and HTTPS `CONNECT` tunnels undergo connection-time DNS resolution, IPv4/IPv6 private IP filtering, and port checks before TCP sockets are opened.
2. **Direct Socket Connection to Pinned IP:** Outbound proxy sockets connect directly to the verified destination IP, preventing DNS rebinding (TOCTOU) at the browser network boundary.
3. **Chromium Egress Lockdown:** Chromium launch arguments enforce `--proxy-server`, `--proxy-bypass-list=<-loopback>`, `--disable-features=WebRtcHideLocalIpsWithMdns`, `--force-webrtc-ip-handling-policy=disable_non_proxied_udp`, and `--disable-direct-sockets`.
4. **Defense-in-Depth CDP Route Interception:** Retains Playwright `page.route("**/*")` to abort media, fonts, and subresources targeting prohibited networks.

### 2.3 IP-Based Rate Limiting & Concurrency Controls
- **Sliding-Window Client Limits:** Configurable per-client limits for general requests (60/min), job creations (20/min), and export downloads (30/min).
- **Anti-Header-Spoofing:** `X-Forwarded-For` and `X-Real-IP` headers are only trusted when the immediate client connection originates from explicitly configured `TRUSTED_PROXIES`.
- **Concurrency Guard:** Tracks active jobs per client IP against `MAX_CONCURRENT_JOBS` (5). Exceeding requests receive `HTTP 429 Too Many Requests` with a valid `Retry-After` header.

### 2.4 Bounded Worker Queue & State Persistence
- **In-Memory Bounded Queue:** `asyncio.Queue` with bounded capacity (`MAX_QUEUE_SIZE=50`) preventing memory exhaustion under traffic surges.
- **Worker Pool:** Bounded worker tasks (`MAX_CONCURRENT_WORKERS=3`) processing jobs sequentially.
- **Startup Crash Recovery:** Automatically inspects the SQLite database on startup, detecting jobs left in active states from an unclean shutdown and marking them `failed` with code `INTERRUPTED_BY_RESTART`.
- **Graceful Shutdown:** Implements a 10-second drain window on shutdown, cancelling remaining jobs cleanly and closing browser contexts.
- **SQLite WAL Mode:** Write-Ahead Logging (`PRAGMA journal_mode=WAL;`) with `busy_timeout=10000ms`, enabling high-throughput concurrent reads and writes without database lock contention.

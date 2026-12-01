# WebSift Implementation Plan

## 1. Roadmap & Phased Execution

WebSift development comprises two major development cycles:
1. **MVP Foundation (Phases 0 through 7):** Core scraping pipeline, dual static/browser engines, BS4/lxml extractors, 8 export formats, Next.js dashboard, Docker Compose.
2. **Release Hardening & Production Readiness (Hardening Phases 1 through 8):** Browser network isolation, IP rate limiting, Caddy reverse proxy, SQLite WAL mode, job lifecycle reliability, 21-step E2E test suite, and performance benchmarks.

---

## 2. Hardening Phase Breakdown

### Phase 1 — Browser Network Isolation
- **Objective:** Establish an enforced network-level outbound security boundary for headless Chromium beyond CDP route interception.
- **Implementation:** Built `EgressProxyServer` (asynchronous DNS-aware forward proxy) in `backend/app/security/proxy.py`.
- **Egress Boundary:** Validates port whitelisting, evaluates DNS `A` and `AAAA` records, prevents DNS rebinding (TOCTOU) by connecting directly to pinned IPs, drops private/metadata/multicast targets, and adds Chromium flags (`--proxy-server`, `--disable-direct-sockets`, WebRTC UDP lockdown).
- **Verification:** 7 dedicated unit and proxy integration tests in `test_browser_isolation.py`.

### Phase 2 — IP-Based Rate Limiting
- **Objective:** Prevent abuse and DoS via configurable client quotas and concurrency limits.
- **Implementation:** Created `IPRateLimiter` in `backend/app/security/rate_limiter.py`.
- **Capabilities:** Sliding-window rate limits for general requests (60/min), job creation (20/min), and exports (30/min). Enforces `MAX_CONCURRENT_JOBS` (5). Returns `HTTP 429` with `Retry-After`. Strictly ignores `X-Forwarded-For` from untrusted upstream hosts.
- **Verification:** Spoofed header rejection and rate limit tests in `test_hardening_phases.py`.

### Phase 3 — Docker Networking & Reverse Proxy
- **Objective:** Eliminate raw container port exposure and provide same-origin API routing.
- **Implementation:** Integrated Caddy 2.9 reverse proxy in `Caddyfile` and `docker-compose.yml`.
- **Architecture:** Only port 80 exposed publicly. Routes `/api/*` to FastAPI and `/*` to Next.js on an internal bridge network (`internal-net`). Configured unbuffered reverse proxying (`flush_interval -1`) for SSE progress events.

### Phase 4 — SQLite Reliability
- **Objective:** Eliminate database lock errors under concurrent read/write loads.
- **Implementation:** Enabled SQLite Write-Ahead Logging (`PRAGMA journal_mode=WAL;`), `synchronous=NORMAL;`, and `busy_timeout=10000;` in `backend/app/db/session.py`.
- **Verification:** Concurrent thread tests in `test_hardening_phases.py` verifying >250 transactions/sec without locks.

### Phase 5 — Job Recovery & Worker Reliability
- **Objective:** Manage job lifecycles cleanly without prematurely introducing Redis/Celery.
- **Implementation:** Built bounded `asyncio.Queue` (`MAX_QUEUE_SIZE=50`) with dedicated worker pool (`MAX_CONCURRENT_WORKERS=3`).
- **Crash Recovery:** Implemented `recover_interrupted_jobs()` on application startup to detect jobs stuck in running states and transition them to `failed` (`INTERRUPTED_BY_RESTART`).
- **Graceful Shutdown:** 10-second drain window, browser context cleanup, and temporary export file purging.

### Phase 6 — Full Application E2E Testing
- **Objective:** Automated end-to-end testing of the complete user workflow.
- **Implementation:** Built `tests/test_full_workflow_e2e.py` covering all 21 steps from submission to export verification, alongside 11 negative and edge-case tests.

### Phase 7 — Performance and Resource Management
- **Objective:** Verify laptop-friendly resource consumption and memory boundaries.
- **Implementation:** Verified 10 MB static body size cap, stress-tested extraction and all 8 exporters with 1,000 links / 200 images / 20 tables, added client-side pagination to the frontend dashboard, and measured Python heap usage.

### Phase 8 — Documentation and Final Release
- **Objective:** Maintain comprehensive, accurate documentation.
- **Implementation:** Updated all architecture documents, threat models, deployment guides, testing strategies, changelogs, and ADRs.

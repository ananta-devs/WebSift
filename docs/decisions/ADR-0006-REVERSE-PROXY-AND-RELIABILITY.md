# ADR-0006: Reverse Proxy Architecture, SQLite Concurrency, and Worker Reliability

## Status
Accepted

## Context
Deploying WebSift in single-node environments requires robust edge routing, database concurrency without locking errors, and reliable asynchronous job execution. Previous setups exposed internal Docker network ports directly and relied on unbound worker concurrency and default SQLite rollback journals, risking database lock contention and orphaned jobs on process restarts.

## Decision
1. **Edge Routing via Caddy Reverse Proxy:**
   - Caddy serves as the sole publicly exposed ingress on port 80.
   - Frontend and backend containers communicate on an internal bridge network (`internal-net`) without public port bindings.
   - All browser API requests target the same-origin `/api/*` path, eliminating CORS overhead and preventing internal Docker hostnames from leaking to client-side JavaScript.
   - Unbuffered proxying (`flush_interval -1`) is configured for Server-Sent Events (`/api/v1/jobs/*/events`).
2. **SQLite Reliability & Concurrency:**
   - Enabled Write-Ahead Logging (`PRAGMA journal_mode=WAL;`).
   - Configured `PRAGMA synchronous=NORMAL;` and `PRAGMA busy_timeout=10000;`.
   - Readers operate non-blockingly alongside concurrent writes, achieving >250 transactions/second without database locks.
3. **Bounded Worker Queue & Lifecycle Management:**
   - In-memory bounded queue (`asyncio.Queue(maxsize=settings.MAX_QUEUE_SIZE)`) with dedicated background worker pool (`MAX_CONCURRENT_WORKERS=3`).
   - Submissions beyond queue capacity return `HTTP 429` with `Retry-After`.
   - Process restart recovery detects orphaned running jobs on startup and transitions them to `failed` with code `INTERRUPTED_BY_RESTART`.
   - Graceful shutdown drains queue and marks running jobs within a 10s deadline.
4. **Distributed Queue Threshold:**
   - Redis/Celery is deliberately avoided for single-node laptop and standalone deployments.
   - A distributed queue (e.g. Redis + Celery/Temporal) becomes necessary only when scaling horizontally across multi-node clusters, requiring cross-machine task distribution, or storing >10,000 pending jobs in durable message brokers.

## Consequences
- **Positive:** Zero external container port leaks, reliable SQLite concurrency, crash-resilient job tracking, clean laptop resource consumption.
- **Negative:** Single-node capacity bound by available CPU and memory limits of the host machine.

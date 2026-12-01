# ADR-0004: Persistent Result Storage and Expiration Strategy

## Status
Accepted

## Context
WebSift processes user-submitted URLs asynchronously. Users need real-time job tracking, historical review of previous runs, and the ability to download exports at any time without re-scraping the remote site. However, unbounded storage of HTML and scraped artifacts can exhaust local disk space.

## Decision
1. **Relational Database via SQLite & SQLAlchemy 2.0:**
   - Use SQLite for zero-config local development and single-node production.
   - Use SQLAlchemy 2.0 ORM to maintain clean abstraction so switching to PostgreSQL requires only a connection string update.
   - Store job metadata (`status`, `url`, `mode`, `duration_ms`, `http_status`, `error_message`) and the complete serialized `ScrapingResult` JSON in the database.
2. **Ephemeral File Export Directory:**
   - Generated export files (XLSX, PDF, CSV, ZIP) are generated on-demand or cached in a dedicated temporary directory (`/tmp/websift/{job_id}/`).
3. **Automatic Expiration Policy:**
   - Every job has an `expires_at` timestamp set to `created_at + 24 hours` (configurable via `WEBSIFT_JOB_TTL_HOURS`).
   - A background janitor thread runs periodically to delete expired database records and purge their corresponding temporary file directories.
4. **Explicit User Deletion:**
   - Users can invoke `DELETE /api/v1/jobs/{job_id}` to immediately purge a job and all its cached artifacts.

## Consequences
- **Positive:** Bounded disk usage, fast lookups, no orphaned export artifacts, zero operational burden with SQLite, easy migration to PostgreSQL if distributed scaling is needed.
- **Negative:** Users cannot access job results older than the TTL (24 hours) unless they have downloaded them.

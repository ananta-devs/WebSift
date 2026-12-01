# WebSift Deployment & Operation Guide

## 1. System Requirements
- **Operating Systems:** Windows 10/11, Ubuntu 22.04+, Debian 12+, macOS 13+
- **Hardware Minimum:** 4 GB RAM, 2 CPU cores, 5 GB free disk space
- **Hardware Recommended:** 16 GB RAM, 8+ CPU cores, SSD storage
- **Software Dependencies:**
  - Python 3.13 (or 3.12+)
  - Node.js 20+ (LTS)
  - Chromium (installed via `playwright install chromium`)
  - Docker & Docker Compose (for reverse-proxied production deployments)

---

## 2. Local Development Setup (Windows / Linux / macOS)

### 2.1 Backend Setup
```bash
# 1. Navigate to backend directory
cd backend

# 2. Activate virtual environment
# Windows PowerShell:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

# 3. Install Python dependencies
uv pip install -r requirements.txt

# 4. Install Playwright browser binaries
playwright install chromium

# 5. Start FastAPI development server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Backend will be accessible at `http://127.0.0.1:8000` with Swagger UI at `http://127.0.0.1:8000/docs`.

### 2.2 Frontend Setup
```bash
# 1. Navigate to frontend directory
cd frontend

# 2. Install Node dependencies
npm install

# 3. Start Next.js development server
npm run dev
```
Frontend will be accessible at `http://localhost:3000`. Next.js rewrites route `/api/v1/*` to `http://127.0.0.1:8000/api/v1/*` automatically in development.

---

## 3. Docker Compose Production Deployment (Hardened)

WebSift provides a reverse-proxied three-tier container architecture via Docker Compose:
- `websift-proxy`: Caddy 2.9 reverse proxy as the sole exposed entry point on `:80` (and `:3000` mapped to `:80`). Routes same-origin `/api/*` to the backend and `/*` to Next.js with unbuffered SSE streaming.
- `websift-backend`: FastAPI running under unprivileged user on `internal-net`, with no host ports exposed.
- `websift-frontend`: Next.js 15 standalone server on `internal-net`, with no host ports exposed.

### 3.1 Launching Containers
```bash
# Build and start all services in detached mode
docker-compose up -d --build

# View container logs
docker-compose logs -f

# Verify service health
docker-compose ps
```

The application is accessible in the browser at `http://localhost` (or `http://localhost:3000`). All client requests communicate via same-origin relative URLs (`/api/v1/...`) without exposing internal Docker hostnames.

### 3.2 Environment Variables Reference
| Variable | Default | Purpose |
|---|---|---|
| `WEBSIFT_ENV` | `production` | Deployment environment (`production` or `development`) |
| `WEBSIFT_HOST` | `0.0.0.0` | Backend binding address inside container |
| `WEBSIFT_PORT` | `8000` | Backend port |
| `WEBSIFT_WORKERS` | `1` | Number of worker processes (MUST be 1 for in-memory rate limiting) |
| `WEBSIFT_DB_URL` | `sqlite:////app/data/websift.db` | SQLAlchemy database URL (SQLite WAL mode) |
| `WEBSIFT_EXPORT_DIR` | `/app/data/exports` | Destination directory for export artifacts |
| `WEBSIFT_SQLITE_BUSY_TIMEOUT_MS` | `10000` | SQLite WAL busy wait timeout in ms |
| `WEBSIFT_MAX_CONCURRENT_JOBS` | `5` | Maximum active jobs per client IP |
| `WEBSIFT_MAX_CONCURRENT_PER_DOMAIN` | `5` | Maximum active jobs per destination domain |
| `WEBSIFT_BROWSER_CONCURRENCY` | `1` | Maximum parallel Chromium rendering instances |
| `WEBSIFT_MAX_QUEUE_SIZE` | `50` | Maximum capacity of the bounded worker queue |
| `WEBSIFT_MAX_CONCURRENT_WORKERS` | `3` | Number of worker consumer tasks |
| `WEBSIFT_RATE_LIMIT_ENABLED` | `true` | Enforces sliding-window IP rate limiting |
| `WEBSIFT_RATE_LIMIT_PER_MINUTE` | `60` | General HTTP request rate limit |
| `WEBSIFT_RATE_LIMIT_JOB_CREATION_PER_MINUTE`| `20` | Job submission rate limit |
| `WEBSIFT_RATE_LIMIT_EXPORT_PER_MINUTE` | `30` | Export download rate limit |
| `WEBSIFT_TRUSTED_PROXIES` | `127.0.0.1,::1,172.16.0.0/12,10.0.0.0/8` | Proxies permitted to set `X-Forwarded-For` / `X-Real-IP` |
| `WEBSIFT_ENABLE_BROWSER_EGRESS_PROXY` | `true` | Outbound DNS-aware forward proxy boundary |
| `WEBSIFT_ALLOWED_OUTBOUND_PORTS` | `80,443` | Outbound port whitelist (default: strictly 80 and 443) |
| `NEXT_PUBLIC_API_URL` | `""` | Base API URL (empty for same-origin reverse proxy) |

---

## 4. Rate Limiting Deployment Policy & Worker Scaling

### 4.1 Single-Process Deployment Policy
In the initial v1.2.x release, the rate limiter stores timestamp buckets in process memory (`IPRateLimiter._requests`).

**Crucial Deployment Constraint:**
The FastAPI backend container MUST be executed with strictly one Uvicorn worker process (`--workers 1` or `WEBSIFT_WORKERS=1`). If multiple worker processes are started, each worker maintains its own isolated memory state, causing rate limits, concurrent job quotas, and domain limits to be partitioned across processes rather than enforced globally.

### 4.2 Requirements for Future Distributed Deployments
For deployments scaling horizontally across multiple container instances or multi-worker processes:
1. **Shared State Store:** Replace in-memory sliding windows with Redis (or Valkey) using sliding-window sorted sets (`ZADD`, `ZREMRANGEBYSCORE`).
2. **Distributed Queue:** Migrate `asyncio.Queue` to a distributed message broker (e.g. Celery + Redis / RabbitMQ).
3. **Database Migration:** Migrate SQLite WAL to a distributed SQL engine (e.g. PostgreSQL) when multiple backend nodes perform concurrent write transactions.
4. **Shared Shared Storage:** Use S3-compatible object storage (e.g. MinIO, AWS S3) for generated export artifacts instead of local volume mounts.

---

## 5. Outbound Egress Security & Allowed Ports

WebSift enforces a strict outbound egress policy:
- **Default Outbound Ports:** Strictly ports `80` and `443`.
- **Alternative Ports:** Common web development or alternative ports (e.g., `8080`, `8443`, `8000`, `3000`) are blocked by default to prevent internal network scanning and service pivoting.
- **Configuring Custom Allowed Ports:** To allow alternative ports for specific authorized targets, append them explicitly to `WEBSIFT_ALLOWED_OUTBOUND_PORTS` in your `.env` or `docker-compose.yml`:
  ```bash
  WEBSIFT_ALLOWED_OUTBOUND_PORTS=80,443,8080,8443
  ```
- **Dangerous System Ports:** Ports such as 21 (FTP), 22 (SSH), 23 (Telnet), 25 (SMTP), 53 (DNS), 445 (SMB), 3306 (MySQL), 5432 (Postgres), 6379 (Redis), 27017 (MongoDB) are strictly rejected regardless of configuration.

---

## 6. Production Security & Reliability Verification
1. **Network Egress Verification:** Headless browser requests pass through `EgressProxyServer`. Any attempt to request private IP ranges (`10.0.0.0/8`, `127.0.0.0/8`, `169.254.169.254`, `192.168.0.0/16`, `::ffff:127.0.0.1`) returns `HTTP 403 Forbidden`.
2. **Reverse Proxy Egress:** Containers communicate over `internal-net`; backend port 8000 and frontend port 3000 are not reachable directly from the host or external networks.
3. **Crash Recovery:** If the container restarts or crashes, pending or in-flight jobs are recovered on startup and transitioned to `failed` with code `INTERRUPTED_BY_SHUTDOWN` or `INTERRUPTED_BY_RESTART`.
4. **Storage Cleanup:** An automated background task purges expired jobs and removes leftover export bundles older than `JOB_TTL_HOURS`.
5. **Non-Root Execution:** Backend runs as unprivileged user `appuser` (UID 10001); Frontend runs as unprivileged user `nextjs` (UID 1001).

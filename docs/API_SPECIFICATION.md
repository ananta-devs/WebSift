# WebSift REST API Specification

## 1. General API Principles
- **Base URL:** `/api/v1`
- **Protocol:** HTTP/1.1 or HTTP/2 over TLS in production
- **Format:** JSON (`application/json`) for payloads; SSE (`text/event-stream`) for streaming
- **Error Format:** Consistent RFC 7807-style JSON error responses:
  ```json
  {
    "error": {
      "code": "SSRF_BLOCKED",
      "message": "Destination resolved to private IP address 192.168.1.50 which is prohibited.",
      "details": {}
    }
  }
  ```

---

## 2. Endpoints

### 2.1 Create Scraping Job
`POST /api/v1/jobs`

Creates a new asynchronous web scraping job.

#### Request Body
```json
{
  "url": "https://example.com/article",
  "mode": "auto"
}
```
- `url` (string, required): Fully qualified HTTP or HTTPS URL.
- `mode` (string, optional, default: `"auto"`): One of `"auto"`, `"static"`, `"playwright"`.

#### Response (201 Created)
```json
{
  "id": "e7b0a88b-8e12-4c6e-9842-7a2e88b8d4f0",
  "url": "https://example.com/article",
  "mode": "auto",
  "status": "pending",
  "created_at": "2026-11-22T16:45:00Z"
}
```

#### Status Codes
- `201 Created`: Job successfully queued.
- `400 Bad Request`: Invalid URL format, unsupported scheme, or malformed JSON.
- `422 Unprocessable Entity`: Schema validation failure.

---

### 2.2 List Recent Jobs
`GET /api/v1/jobs?limit=10`

Retrieves a paginated list of recent scraping jobs for history tracking.

#### Response (200 OK)
```json
[
  {
    "id": "e7b0a88b-8e12-4c6e-9842-7a2e88b8d4f0",
    "url": "https://example.com/article",
    "mode": "auto",
    "status": "completed",
    "http_status": 200,
    "duration_ms": 1240,
    "created_at": "2026-11-22T16:45:00Z",
    "completed_at": "2026-11-22T16:45:01Z"
  }
]
```

---

### 2.3 Get Job Status
`GET /api/v1/jobs/{job_id}`

Retrieves current status, metrics, and error state for a specific job.

#### Response (200 OK)
```json
{
  "id": "e7b0a88b-8e12-4c6e-9842-7a2e88b8d4f0",
  "url": "https://example.com/article",
  "mode": "auto",
  "status": "completed",
  "http_status": 200,
  "duration_ms": 1240,
  "error_code": null,
  "error_message": null,
  "created_at": "2026-11-22T16:45:00Z",
  "started_at": "2026-11-22T16:45:00Z",
  "completed_at": "2026-11-22T16:45:01Z"
}
```

#### Status Codes
- `200 OK`: Job found.
- `404 Not Found`: Job does not exist or has expired.

---

### 2.4 Stream Job Progress (SSE)
`GET /api/v1/jobs/{job_id}/events`

Provides real-time event streaming of job state transitions.

#### Response Headers
```
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
```

#### Stream Event Payloads
```
event: progress
data: {"stage": "VALIDATING_URL", "message": "Normalizing URL and resolving DNS...", "timestamp": "2026-11-22T16:45:00.100Z"}

event: progress
data: {"stage": "CHECKING_ROBOTS", "message": "Evaluating robots.txt compliance...", "timestamp": "2026-11-22T16:45:00.350Z"}

event: progress
data: {"stage": "FETCHING_PAGE", "message": "Performing secure HTTP request with pinned IP...", "timestamp": "2026-11-22T16:45:00.600Z"}

event: progress
data: {"stage": "EXTRACTING_DATA", "message": "Parsing DOM and extracting content blocks...", "timestamp": "2026-11-22T16:45:00.900Z"}

event: completed
data: {"stage": "READY", "message": "Scraping successfully finished.", "duration_ms": 1240}
```

---

### 2.5 Get Scraping Result
`GET /api/v1/jobs/{job_id}/result`

Returns the full normalized extraction result JSON.

#### Response (200 OK)
Returns the `ScrapingResult` schema defined in `DATA_SCHEMA.md`.

#### Status Codes
- `200 OK`: Results available.
- `400 Bad Request`: Job has not yet finished or failed.
- `404 Not Found`: Job ID not found.

---

### 2.6 Download Scraping Result
`GET /api/v1/jobs/{job_id}/download/{format}`

Downloads the extracted data in the requested file format.

#### Path Parameters
- `format` (string, required): One of:
  - `json` -> `application/json`
  - `csv` -> `text/csv` (or `application/zip` for bundled CSVs)
  - `xlsx` -> `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
  - `pdf` -> `application/pdf`
  - `txt` -> `text/plain`
  - `markdown` -> `text/markdown`
  - `html` -> `text/html`
  - `zip` -> `application/zip`

#### Response (200 OK)
Streams the file content with appropriate `Content-Disposition: attachment; filename="websift-{job_id}.{ext}"`.

#### Status Codes
- `200 OK`: File downloaded successfully.
- `400 Bad Request`: Job incomplete, failed, or invalid format specified.
- `404 Not Found`: Job not found.

---

### 2.7 Delete Scraping Job
`DELETE /api/v1/jobs/{job_id}`

Deletes the job record, database rows, and any generated export files from the temporary cache.

#### Response (200 OK)
```json
{
  "message": "Job e7b0a88b-8e12-4c6e-9842-7a2e88b8d4f0 successfully deleted."
}
```

#### Status Codes
- `200 OK`: Successfully deleted.
- `404 Not Found`: Job does not exist.

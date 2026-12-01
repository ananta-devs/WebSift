# Topic Research — API Specification

## 1. Route Summary

Base URL prefix: `/api/v1/research`

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/jobs` | Create and enqueue a topic research job |
| `GET` | `/jobs` | List recent topic research jobs |
| `GET` | `/jobs/{job_id}` | Retrieve research job status & metrics |
| `GET` | `/jobs/{job_id}/events` | SSE live progress stream |
| `GET` | `/jobs/{job_id}/result` | Retrieve full research payload |
| `GET` | `/jobs/{job_id}/sources` | Retrieve list of research sources |
| `GET` | `/jobs/{job_id}/sources/{source_id}` | Retrieve single source extraction detail |
| `GET` | `/jobs/{job_id}/download/{format}` | Export research report (8 formats) |
| `DELETE` | `/jobs/{job_id}` | Delete research job and associated records |

## 2. Endpoint Details

### 2.1 POST `/jobs`
**Request Body:**
```json
{
  "query": "Machine Learning in Healthcare",
  "category": "general",
  "language": "all",
  "time_range": null,
  "safesearch": 1,
  "source_limit": 8,
  "mode": "auto"
}
```

**Response (HTTP 201 Created):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "query": "Machine Learning in Healthcare",
  "normalized_query": "machine learning in healthcare",
  "provider": "searxng",
  "status": "pending",
  "category": "general",
  "language": "all",
  "time_range": null,
  "requested_source_limit": 8,
  "candidates_found": 0,
  "sources_selected": 0,
  "sources_scraped": 0,
  "sources_failed": 0,
  "created_at": "2026-11-23T04:30:00Z",
  "expires_at": "2026-11-24T04:30:00Z"
}
```

### 2.2 GET `/jobs/{job_id}/events` (SSE)
Streams events with format `event: {type}\ndata: {json}\n\n`:
- `event: progress`: live state changes
- `event: completed`: terminal success
- `event: failed`: terminal failure

### 2.3 GET `/jobs/{job_id}/result`
Returns `ResearchResult` structure containing:
- `job_id`: string
- `query`: string
- `overview`: metadata and high-level findings
- `findings`: array of extractive findings with `citations: ["S1", "S2"]`
- `sources`: array of source cards (`source_identifier`, `title`, `url`, `scraping_status`, etc.)
- `candidates`: all discovered candidates including unselected ones
- `references`: ordered bibliographic citations

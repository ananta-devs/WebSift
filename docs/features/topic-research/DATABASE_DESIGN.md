# Topic Research — Database Design

## 1. Schema Overview

The topic research subsystem introduces four relational tables alongside existing `jobs` and `job_events` tables.

```
+-------------------------------------------------------+
|                     research_jobs                     |
+-------------------------------------------------------+
| id (UUID, PK)                                         |
| query (VARCHAR 512)                                   |
| normalized_query (VARCHAR 512)                        |
| provider (VARCHAR 32)                                 |
| status (VARCHAR 32)                                   |
| category (VARCHAR 32)                                 |
| language (VARCHAR 16)                                 |
| time_range (VARCHAR 16)                               |
| requested_source_limit (INT)                          |
| candidates_found (INT)                                |
| sources_selected (INT)                                |
| sources_scraped (INT)                                 |
| sources_failed (INT)                                  |
| error_code (VARCHAR 64)                               |
| error_message (TEXT)                                  |
| result_data (TEXT / JSON)                             |
| created_at (DATETIME)                                 |
| started_at (DATETIME)                                 |
| completed_at (DATETIME)                               |
| expires_at (DATETIME)                                 |
+-------------------------------------------------------+
                           | 1
                           |
                           | N
+--------------------------v----------------------------+
|                  search_candidates                    |
+-------------------------------------------------------+
| id (INT, PK AUTOINC)                                  |
| research_job_id (VARCHAR 36, FK -> research_jobs.id)  |
| title (VARCHAR 512)                                   |
| url (VARCHAR 2048)                                    |
| normalized_url (VARCHAR 2048)                         |
| domain (VARCHAR 255)                                  |
| snippet (TEXT)                                        |
| provider (VARCHAR 32)                                 |
| source_engine (VARCHAR 32)                            |
| original_rank (INT)                                   |
| language (VARCHAR 16)                                 |
| published_at (VARCHAR 64)                             |
| provider_fetched_at (DATETIME)                        |
| is_selected (BOOLEAN)                                 |
+-------------------------------------------------------+
                           | 1
                           |
                           | N
+--------------------------v----------------------------+
|                   research_sources                    |
+-------------------------------------------------------+
| id (INT, PK AUTOINC)                                  |
| research_job_id (VARCHAR 36, FK -> research_jobs.id)  |
| source_identifier (VARCHAR 16) -- e.g. 'S1', 'S2'    |
| title (VARCHAR 512)                                   |
| original_url (VARCHAR 2048)                           |
| final_url (VARCHAR 2048)                              |
| canonical_url (VARCHAR 2048)                          |
| domain (VARCHAR 255)                                  |
| author (VARCHAR 255)                                  |
| published_at (VARCHAR 64)                             |
| retrieved_at (DATETIME)                               |
| search_provider (VARCHAR 32)                          |
| original_rank (INT)                                   |
| search_snippet (TEXT)                                 |
| scraping_status (VARCHAR 32)                          |
| extraction_method (VARCHAR 32)                        |
| robots_decision (VARCHAR 32)                          |
| http_status (INT)                                     |
| extraction_error (TEXT)                               |
| extracted_data (TEXT / JSON)                          |
+-------------------------------------------------------+
                           | 1
                           |
                           | N
+--------------------------v----------------------------+
|                  evidence_passages                    |
+-------------------------------------------------------+
| id (INT, PK AUTOINC)                                  |
| research_job_id (VARCHAR 36, FK -> research_jobs.id)  |
| source_id (INT, FK -> research_sources.id)            |
| citation_identifier (VARCHAR 16)                      |
| passage_text (TEXT)                                   |
| relevance_score (FLOAT)                               |
| section_heading (VARCHAR 255)                         |
| paragraph_index (INT)                                 |
| created_at (DATETIME)                                 |
+-------------------------------------------------------+
```

## 2. Cascade Deletion & Retention

1. **Foreign Key Cascades:** Every child record (`search_candidates`, `research_sources`, `evidence_passages`) defines `ondelete="CASCADE"` referencing `research_jobs.id`.
2. **TTL Purging:** Background periodic cleanup (`periodic_cleanup()`) deletes research jobs where `expires_at < utc_now()` and status in (`completed`, `completed_with_warnings`, `failed`).
3. **Storage Portability:** SQLite WAL mode with full compatibility for future PostgreSQL migrations (standard types, no vendor-locked syntax).

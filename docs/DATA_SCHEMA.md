# WebSift Data Schema Specification

## 1. Overview
WebSift uses strict Pydantic v2 schemas for internal pipelines, serialization, and API contracts. This document formalizes the database models and the normalized scraping data schema.

---

## 2. Database Models (SQLite / SQLAlchemy)

### 2.1 Table: `jobs`
Stores scraping job requests, execution lifecycle metadata, and resulting structured output.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(36)` | PRIMARY KEY | Unique UUIDv4 identifier for the job |
| `url` | `VARCHAR(2048)` | NOT NULL | Input URL to scrape |
| `mode` | `VARCHAR(16)` | NOT NULL, DEFAULT `'auto'` | Scraping mode: `auto`, `static`, `playwright` |
| `status` | `VARCHAR(24)` | NOT NULL, DEFAULT `'pending'` | Lifecycle status: `pending`, `validating`, `fetching`, `rendering`, `extracting`, `completed`, `failed` |
| `http_status` | `INTEGER` | NULLABLE | HTTP response code from target server |
| `duration_ms` | `INTEGER` | NULLABLE | End-to-end execution duration in milliseconds |
| `error_code` | `VARCHAR(64)` | NULLABLE | Machine-readable error code (e.g. `SSRF_BLOCKED`, `ROBOTS_DISALLOWED`) |
| `error_message` | `TEXT` | NULLABLE | Human-readable explanation of failure |
| `result_data` | `TEXT` (JSON) | NULLABLE | Full serialized normalized scraping payload |
| `created_at` | `DATETIME` | NOT NULL | Timestamp when job was enqueued |
| `started_at` | `DATETIME` | NULLABLE | Timestamp when worker initiated processing |
| `completed_at`| `DATETIME` | NULLABLE | Timestamp when job reached terminal state |
| `expires_at` | `DATETIME` | NOT NULL | Expiration timestamp (default: `created_at` + 24 hours) |

### 2.2 Table: `job_events`
Stores sequential progress transitions for Server-Sent Events and historical audit trails.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | PRIMARY KEY AUTOINCREMENT | Event sequence identifier |
| `job_id` | `VARCHAR(36)` | FOREIGN KEY (`jobs.id`), NOT NULL | Owning job identifier |
| `stage` | `VARCHAR(32)` | NOT NULL | Pipeline stage (e.g., `VALIDATING`, `FETCHING`, etc.) |
| `message` | `VARCHAR(512)` | NOT NULL | Descriptive progress message |
| `timestamp` | `DATETIME` | NOT NULL | Event trigger time |

---

## 3. Normalized Extraction Data Schema

Every successful scraping job serializes into a standard JSON payload complying with the `ScrapingResult` model.

### 3.1 Pydantic Model Hierarchy

```python
class PageInfo(BaseModel):
    requested_url: str
    final_url: str
    domain: str
    title: str
    meta_description: str | None = None
    canonical_url: str | None = None
    language: str | None = None
    http_status: int
    content_type: str | None = None
    fetch_timestamp: str
    duration_seconds: float
    extraction_method: Literal["static", "playwright"]
    robots_decision: Literal["allowed", "disallowed", "missing", "error"]
    warnings: list[str] = []

class TextExtraction(BaseModel):
    main_text: str
    paragraphs: list[str] = []
    word_count: int
    character_count: int

class HeadingItem(BaseModel):
    index: int
    level: int  # 1 for h1, 2 for h2, etc.
    text: str

class LinkItem(BaseModel):
    index: int
    href: str
    resolved_url: str
    text: str
    is_internal: bool
    rel: list[str] = []
    target: str | None = None

class ImageItem(BaseModel):
    index: int
    src: str
    resolved_url: str
    alt: str = ""
    title: str = ""
    width: int | None = None
    height: int | None = None
    loading: str | None = None
    srcset: list[str] = []

class TableItem(BaseModel):
    index: int
    caption: str | None = None
    headers: list[str] = []
    rows: list[list[str]] = []
    row_count: int
    col_count: int

class MetadataBundle(BaseModel):
    standard: dict[str, str] = {}
    open_graph: dict[str, str] = {}
    twitter_card: dict[str, str] = {}
    robots: str | None = None
    canonical: str | None = None

class ExtractionStats(BaseModel):
    text_length: int
    word_count: int
    heading_count: int
    link_count: int
    internal_link_count: int
    external_link_count: int
    image_count: int
    table_count: int
    structured_data_count: int

class ScrapingResult(BaseModel):
    job_id: str
    page_info: PageInfo
    text: TextExtraction
    headings: list[HeadingItem] = []
    links: list[LinkItem] = []
    images: list[ImageItem] = []
    tables: list[TableItem] = []
    metadata: MetadataBundle
    structured_data: list[dict[str, Any]] = []
    sanitized_html: str
    stats: ExtractionStats
```

---

## 4. Export Schemas

### 4.1 XLSX Worksheet Definitions
1. **Overview:** Property-Value pairs for PageInfo, HTTP status, and ExtractionStats.
2. **Text:** Clean paragraph breakdown, line by line.
3. **Headings:** Columns: `Index`, `Level`, `Tag`, `Text`.
4. **Links:** Columns: `Index`, `Text`, `Resolved URL`, `Original Href`, `Type (Internal/External)`, `Rel`, `Target`.
5. **Images:** Columns: `Index`, `Resolved URL`, `Alt Text`, `Width`, `Height`, `Loading`.
6. **Tables:** Flattened table representations separated by table index and caption headers.
7. **Metadata:** Columns: `Category`, `Key`, `Value`.
8. **Structured Data:** Formatted JSON-LD blocks with entry indices.

### 4.2 CSV Schemas
- `links.csv`: `index,text,resolved_url,original_href,is_internal,rel,target`
- `images.csv`: `index,resolved_url,alt,width,height,loading`
- `headings.csv`: `index,level,text`
- `tables.csv`: Sequential rows prefixed with `table_index,row_index`.
- `metadata.csv`: `category,key,value`

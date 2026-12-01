from typing import Any, Literal

from pydantic import BaseModel, Field


class PageInfo(BaseModel):
    requested_url: str
    final_url: str
    domain: str
    title: str = ""
    meta_description: str | None = None
    canonical_url: str | None = None
    language: str | None = None
    http_status: int = 200
    content_type: str | None = None
    fetch_timestamp: str
    duration_seconds: float = 0.0
    extraction_method: Literal["static", "playwright"] = "static"
    robots_decision: Literal["allowed", "disallowed", "missing", "error"] = "missing"
    warnings: list[str] = Field(default_factory=list)


class TextExtraction(BaseModel):
    main_text: str = ""
    paragraphs: list[str] = Field(default_factory=list)
    list_items: list[str] = Field(default_factory=list)
    article_content: str | None = None
    word_count: int = 0
    character_count: int = 0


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
    link_type: str = "standard"  # internal, external, mailto, tel, anchor, javascript
    rel: list[str] = Field(default_factory=list)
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
    srcset: list[str] = Field(default_factory=list)


class TableItem(BaseModel):
    index: int
    caption: str | None = None
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    row_count: int = 0
    col_count: int = 0


class MetadataBundle(BaseModel):
    standard: dict[str, str] = Field(default_factory=dict)
    open_graph: dict[str, str] = Field(default_factory=dict)
    twitter_card: dict[str, str] = Field(default_factory=dict)
    robots: str | None = None
    canonical: str | None = None


class ExtractionStats(BaseModel):
    text_length: int = 0
    word_count: int = 0
    heading_count: int = 0
    link_count: int = 0
    internal_link_count: int = 0
    external_link_count: int = 0
    image_count: int = 0
    table_count: int = 0
    structured_data_count: int = 0


class ScrapingResult(BaseModel):
    job_id: str
    page_info: PageInfo
    text: TextExtraction
    headings: list[HeadingItem] = Field(default_factory=list)
    links: list[LinkItem] = Field(default_factory=list)
    images: list[ImageItem] = Field(default_factory=list)
    tables: list[TableItem] = Field(default_factory=list)
    metadata: MetadataBundle = Field(default_factory=MetadataBundle)
    structured_data: list[dict[str, Any]] = Field(default_factory=list)
    sanitized_html: str = ""
    stats: ExtractionStats = Field(default_factory=ExtractionStats)

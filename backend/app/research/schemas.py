import json
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class SearchCandidateSchema(BaseModel):
    id: int | None = None
    title: str
    url: str
    normalized_url: str
    domain: str
    snippet: str | None = None
    provider: str
    source_engine: str | None = None
    original_rank: int
    language: str | None = None
    published_at: str | None = None
    provider_fetched_at: datetime | None = None
    is_selected: bool = False

    class Config:
        from_attributes = True


class EvidencePassageSchema(BaseModel):
    id: int | None = None
    source_id: int | None = None
    citation_identifier: str  # e.g., "S1"
    passage_text: str
    relevance_score: float = 0.0
    section_heading: str | None = None
    paragraph_index: int | None = None
    source_url: str | None = None
    source_title: str | None = None

    class Config:
        from_attributes = True


class ResearchSourceSchema(BaseModel):
    id: int | None = None
    source_identifier: str  # e.g., "S1"
    title: str
    original_url: str
    final_url: str | None = None
    canonical_url: str | None = None
    domain: str
    author: str | None = None
    published_at: str | None = None
    retrieved_at: datetime | None = None
    search_provider: str
    original_rank: int
    search_snippet: str | None = None
    scraping_status: Literal[
        "scraped",
        "partial",
        "discovered_only",
        "robots_disallowed",
        "failed",
        "unsupported",
    ] = "discovered_only"
    extraction_method: str | None = None  # static, playwright
    robots_decision: str | None = None
    http_status: int | None = None
    extraction_error: str | None = None
    extracted_data: dict[str, Any] | None = None

    @field_validator("extracted_data", mode="before")
    @classmethod
    def parse_extracted_data(cls, v: Any) -> Any:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return None
        return v

    class Config:
        from_attributes = True


class FindingItem(BaseModel):
    text: str
    citation_identifier: str  # "S1"
    citations: list[str] = Field(default_factory=list)  # ["S1"]
    source_title: str
    source_url: str
    relevance_score: float = 0.0
    section_heading: str | None = None


class ReferenceItem(BaseModel):
    citation_identifier: str  # "S1"
    title: str
    url: str
    domain: str
    published_at: str | None = None
    scraping_status: str
    provider_rank: int


class ResearchOverview(BaseModel):
    query: str
    normalized_query: str
    provider: str
    category: str
    language: str
    time_range: str | None = None
    candidates_found: int = 0
    unique_candidates: int = 0
    sources_selected: int = 0
    sources_scraped: int = 0
    sources_restricted: int = 0
    sources_failed: int = 0
    evidence_count: int = 0
    created_at: datetime
    completed_at: datetime | None = None
    duration_ms: int | None = None


class ResearchResultSchema(BaseModel):
    job_id: str
    query: str
    overview: ResearchOverview
    findings: list[FindingItem] = Field(default_factory=list)
    sources: list[ResearchSourceSchema] = Field(default_factory=list)
    candidates: list[SearchCandidateSchema] = Field(default_factory=list)
    references: list[ReferenceItem] = Field(default_factory=list)


class ResearchJobCreateRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500, description="Topic, question, or keyword to research")
    category: Literal["general", "news", "science"] = Field("general", description="Search category")
    language: str = Field("all", description="Language filter (ISO 639-1 code or 'all')")
    time_range: str | None = Field(None, description="Freshness filter: day, week, month, year")
    safesearch: int = Field(1, ge=0, le=2, description="SafeSearch level: 0 (off), 1 (moderate), 2 (strict)")
    source_limit: int = Field(8, ge=1, le=12, description="Target number of webpages to scrape (1 to 12)")
    mode: Literal["auto", "static", "playwright"] = Field("auto", description="Scraping mode")


class ResearchJobEventResponse(BaseModel):
    stage: str
    message: str
    timestamp: datetime

    class Config:
        from_attributes = True


class ResearchJobResponse(BaseModel):
    id: str
    query: str
    normalized_query: str
    provider: str
    status: str
    category: str
    language: str
    time_range: str | None = None
    requested_source_limit: int
    mode: str
    candidates_found: int
    sources_selected: int
    sources_scraped: int
    sources_failed: int
    duration_ms: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    expires_at: datetime

    class Config:
        from_attributes = True


class ResearchJobDetailResponse(ResearchJobResponse):
    events: list[ResearchJobEventResponse] = []
    candidates: list[SearchCandidateSchema] = []
    sources: list[ResearchSourceSchema] = []

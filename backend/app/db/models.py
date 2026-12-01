import uuid
from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


def is_expired(dt: datetime | None) -> bool:
    """Safely checks if a datetime has passed, handling both SQLite naive and aware datetimes."""
    if not dt:
        return False
    now = utc_now()
    if dt.tzinfo is None:
        return dt < now.replace(tzinfo=None)
    return dt < now


class Job(Base):
    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    url = Column(String(2048), nullable=False)
    mode = Column(String(16), nullable=False, default="auto")  # auto, static, playwright
    status = Column(
        String(24), nullable=False, default="pending"
    )  # pending, validating, fetching, rendering, extracting, completed, failed
    http_status = Column(Integer, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    error_code = Column(String(64), nullable=True)
    error_message = Column(Text, nullable=True)
    result_data = Column(Text, nullable=True)  # Serialized JSON

    created_at = Column(DateTime, default=utc_now, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=False)

    events = relationship("JobEvent", back_populates="job", cascade="all, delete-orphan", order_by="JobEvent.id")


class JobEvent(Base):
    __tablename__ = "job_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(36), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    stage = Column(String(32), nullable=False)
    message = Column(String(512), nullable=False)
    timestamp = Column(DateTime, default=utc_now, nullable=False)

    job = relationship("Job", back_populates="events")


# ==============================================================================
# Topic Research Models (v1.3.0)
# ==============================================================================


class ResearchJob(Base):
    __tablename__ = "research_jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    query = Column(String(512), nullable=False)
    normalized_query = Column(String(512), nullable=False)
    provider = Column(String(32), nullable=False, default="searxng")
    status = Column(
        String(32), nullable=False, default="pending"
    )  # pending, discovering, validating_sources, scraping_sources, extracting_evidence, preparing_results, completed, completed_with_warnings, failed, cancelled
    category = Column(String(32), nullable=False, default="general")
    language = Column(String(16), nullable=False, default="all")
    time_range = Column(String(16), nullable=True)
    requested_source_limit = Column(Integer, nullable=False, default=8)
    mode = Column(String(16), nullable=False, default="auto")  # auto, static, playwright

    candidates_found = Column(Integer, default=0)
    sources_selected = Column(Integer, default=0)
    sources_scraped = Column(Integer, default=0)
    sources_failed = Column(Integer, default=0)

    duration_ms = Column(Integer, nullable=True)
    error_code = Column(String(64), nullable=True)
    error_message = Column(Text, nullable=True)
    result_data = Column(Text, nullable=True)  # Serialized ResearchResult JSON

    created_at = Column(DateTime, default=utc_now, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=False)

    events = relationship(
        "ResearchJobEvent",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="ResearchJobEvent.id",
    )
    candidates = relationship(
        "SearchCandidate",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="SearchCandidate.original_rank",
    )
    sources = relationship(
        "ResearchSource",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="ResearchSource.id",
    )
    evidence_passages = relationship(
        "EvidencePassage",
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="EvidencePassage.relevance_score.desc()",
    )


class ResearchJobEvent(Base):
    __tablename__ = "research_job_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(
        String(36),
        ForeignKey("research_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage = Column(String(32), nullable=False)
    message = Column(String(512), nullable=False)
    timestamp = Column(DateTime, default=utc_now, nullable=False)

    job = relationship("ResearchJob", back_populates="events")


class SearchCandidate(Base):
    __tablename__ = "search_candidates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    research_job_id = Column(
        String(36),
        ForeignKey("research_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(512), nullable=False)
    url = Column(String(2048), nullable=False)
    normalized_url = Column(String(2048), nullable=False)
    domain = Column(String(255), nullable=False)
    snippet = Column(Text, nullable=True)
    provider = Column(String(32), nullable=False)
    source_engine = Column(String(32), nullable=True)
    original_rank = Column(Integer, nullable=False)
    language = Column(String(16), nullable=True)
    published_at = Column(String(64), nullable=True)
    provider_fetched_at = Column(DateTime, nullable=True)
    is_selected = Column(Integer, default=0)  # 0 or 1 for SQLite compatibility

    job = relationship("ResearchJob", back_populates="candidates")


class ResearchSource(Base):
    __tablename__ = "research_sources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    research_job_id = Column(
        String(36),
        ForeignKey("research_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_identifier = Column(String(16), nullable=False)  # e.g. "S1", "S2"
    title = Column(String(512), nullable=False)
    original_url = Column(String(2048), nullable=False)
    final_url = Column(String(2048), nullable=True)
    canonical_url = Column(String(2048), nullable=True)
    domain = Column(String(255), nullable=False)
    author = Column(String(255), nullable=True)
    published_at = Column(String(64), nullable=True)
    retrieved_at = Column(DateTime, default=utc_now, nullable=False)
    search_provider = Column(String(32), nullable=False)
    original_rank = Column(Integer, nullable=False)
    search_snippet = Column(Text, nullable=True)
    scraping_status = Column(
        String(32), nullable=False, default="discovered_only"
    )  # scraped, partial, discovered_only, robots_disallowed, failed, unsupported
    extraction_method = Column(String(32), nullable=True)  # static, playwright
    robots_decision = Column(String(32), nullable=True)  # allowed, disallowed, missing, error
    http_status = Column(Integer, nullable=True)
    extraction_error = Column(Text, nullable=True)
    extracted_data = Column(Text, nullable=True)  # Serialized ScrapingResult JSON

    job = relationship("ResearchJob", back_populates="sources")
    evidence = relationship(
        "EvidencePassage",
        back_populates="source",
        cascade="all, delete-orphan",
        order_by="EvidencePassage.relevance_score.desc()",
    )


class EvidencePassage(Base):
    __tablename__ = "evidence_passages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    research_job_id = Column(
        String(36),
        ForeignKey("research_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_id = Column(
        Integer,
        ForeignKey("research_sources.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    citation_identifier = Column(String(16), nullable=False)  # "S1"
    passage_text = Column(Text, nullable=False)
    relevance_score = Column(Integer, nullable=False, default=0)  # integer 0-100 or float
    section_heading = Column(String(255), nullable=True)
    paragraph_index = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    job = relationship("ResearchJob", back_populates="evidence_passages")
    source = relationship("ResearchSource", back_populates="evidence")

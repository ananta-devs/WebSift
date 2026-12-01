from datetime import UTC, datetime
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from app.engine.base import RawFetchResult
from app.extractors.headings import HeadingsExtractor
from app.extractors.images import ImagesExtractor
from app.extractors.links import LinksExtractor
from app.extractors.metadata import MetadataExtractor
from app.extractors.structured import StructuredDataExtractor
from app.extractors.tables import TablesExtractor
from app.extractors.text import TextExtractor
from app.schemas.result import (
    ExtractionStats,
    PageInfo,
    ScrapingResult,
)
from app.security.sanitizer import sanitize_html


class ExtractionPipeline:
    """Orchestrates all domain extractors and produces a normalized ScrapingResult."""

    @staticmethod
    def process(job_id: str, raw: RawFetchResult, robots_decision: str = "allowed") -> ScrapingResult:
        # Parse DOM with lxml for performance, falling back to html.parser
        try:
            soup = BeautifulSoup(raw.html_content, "lxml")
        except Exception:
            soup = BeautifulSoup(raw.html_content, "html.parser")

        # 1. Page Info & Metadata
        metadata = MetadataExtractor.extract(soup)

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""
        if not title:
            title = metadata.open_graph.get("og:title") or metadata.standard.get("title") or ""

        meta_desc = (
            metadata.standard.get("description")
            or metadata.open_graph.get("og:description")
            or metadata.twitter_card.get("twitter:description")
        )

        html_tag = soup.find("html")
        lang = html_tag.get("lang") if html_tag and html_tag.get("lang") else None
        if not lang:
            lang = raw.headers.get("content-language")

        domain = urlparse(raw.final_url).netloc.lower()

        page_info = PageInfo(
            requested_url=raw.requested_url,
            final_url=raw.final_url,
            domain=domain,
            title=title,
            meta_description=meta_desc,
            canonical_url=metadata.canonical,
            language=lang,
            http_status=raw.status_code,
            content_type=raw.content_type,
            fetch_timestamp=datetime.now(UTC).isoformat(),
            duration_seconds=raw.duration_seconds,
            extraction_method="playwright" if raw.engine_used == "playwright" else "static",
            robots_decision=robots_decision,
            warnings=raw.warnings,
        )

        # 2. Text Extraction
        text_data = TextExtractor.extract(soup)

        # 3. Headings
        headings = HeadingsExtractor.extract(soup)

        # 4. Links
        links = LinksExtractor.extract(soup, raw.final_url)
        internal_count = sum(1 for link in links if link.is_internal)
        external_count = len(links) - internal_count

        # 5. Images
        images = ImagesExtractor.extract(soup, raw.final_url)

        # 6. Tables
        tables = TablesExtractor.extract(soup)

        # 7. Structured Data
        structured = StructuredDataExtractor.extract(soup)

        # 8. Sanitized HTML for safe reader view
        cleaned_html = sanitize_html(raw.html_content)

        # 9. Summary Statistics
        stats = ExtractionStats(
            text_length=text_data.character_count,
            word_count=text_data.word_count,
            heading_count=len(headings),
            link_count=len(links),
            internal_link_count=internal_count,
            external_link_count=external_count,
            image_count=len(images),
            table_count=len(tables),
            structured_data_count=len(structured),
        )

        return ScrapingResult(
            job_id=job_id,
            page_info=page_info,
            text=text_data,
            headings=headings,
            links=links,
            images=images,
            tables=tables,
            metadata=metadata,
            structured_data=structured,
            sanitized_html=cleaned_html,
            stats=stats,
        )

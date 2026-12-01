import asyncio
import logging
from datetime import UTC, datetime

from app.config import settings
from app.engine.router import scraping_router
from app.extractors.pipeline import ExtractionPipeline
from app.research.schemas import ResearchSourceSchema, SearchCandidateSchema
from app.security.robots import robots_checker

logger = logging.getLogger(__name__)


class ResearchScrapingPipeline:
    """
    Coordinates bounded, multi-source scraping for Topic Research.
    Reuses existing StaticEngine, BrowserEngine, ExtractionPipeline, and robots_checker.
    """

    def __init__(self, concurrency_limit: int | None = None):
        self.semaphore = asyncio.Semaphore(
            concurrency_limit or settings.RESEARCH_STATIC_CONCURRENCY or 2
        )

    async def scrape_sources(
        self,
        job_id: str,
        candidates: list[SearchCandidateSchema],
        mode: str = "auto",
        progress_cb=None,
    ) -> list[ResearchSourceSchema]:
        sources: list[ResearchSourceSchema] = []

        # 1. Assign stable source identifiers S1, S2, ...
        for idx, cand in enumerate(candidates):
            source_id = f"S{idx + 1}"
            src = ResearchSourceSchema(
                source_identifier=source_id,
                title=cand.title,
                original_url=cand.url,
                domain=cand.domain,
                published_at=cand.published_at,
                retrieved_at=datetime.now(UTC),
                search_provider=cand.provider,
                original_rank=cand.original_rank,
                search_snippet=cand.snippet,
                scraping_status="discovered_only",
            )
            sources.append(src)

        # 2. Concurrently scrape each source respecting bounded semaphore
        tasks = [
            self._scrape_single_source(job_id, src, mode, progress_cb)
            for src in sources
        ]
        scraped_sources = await asyncio.gather(*tasks, return_exceptions=False)
        return list(scraped_sources)

    async def _scrape_single_source(
        self,
        job_id: str,
        source: ResearchSourceSchema,
        mode: str,
        progress_cb=None,
    ) -> ResearchSourceSchema:
        target_url = source.original_url

        if progress_cb:
            await progress_cb(
                "CHECKING_ROBOTS",
                f"Checking robots.txt for [{source.source_identifier}] {source.domain}...",
                {"source_id": source.source_identifier, "url": target_url},
            )

        # 1. Robots.txt Compliance Check (RFC 9309)
        try:
            allowed, decision, msg = await robots_checker.check_url_allowed(target_url)
            source.robots_decision = decision
            if not allowed:
                source.scraping_status = "robots_disallowed"
                source.extraction_error = f"Scraping halted by robots.txt: {msg}"
                if progress_cb:
                    await progress_cb(
                        "SOURCE_RESTRICTED",
                        f"[{source.source_identifier}] Blocked by robots.txt: {msg}",
                        {"source_id": source.source_identifier, "status": "robots_disallowed"},
                    )
                return source
        except Exception as e:
            source.robots_decision = "error"
            logger.warning(f"Robots check error for {target_url}: {e}")

        # 2. Bounded Scraping Execution
        async with self.semaphore:
            if progress_cb:
                await progress_cb(
                    "SCRAPING_SOURCE",
                    f"Scraping [{source.source_identifier}] {source.domain}...",
                    {"source_id": source.source_identifier, "url": target_url},
                )

            try:
                raw_result = await scraping_router.fetch(target_url, mode=mode)
                source.http_status = raw_result.status_code
                source.final_url = raw_result.final_url
                source.extraction_method = "playwright" if raw_result.engine_used == "playwright" else "static"

                if raw_result.status_code >= 400:
                    source.scraping_status = "failed"
                    source.extraction_error = f"HTTP status error: {raw_result.status_code}"
                    return source

                # 3. Extraction Pipeline
                scraping_res = ExtractionPipeline.process(
                    job_id=job_id,
                    raw=raw_result,
                    robots_decision=source.robots_decision or "allowed",
                )

                source.title = scraping_res.page_info.title or source.title
                source.canonical_url = scraping_res.page_info.canonical_url
                source.scraping_status = "scraped"
                source.extracted_data = scraping_res.model_dump(mode="json")

                if progress_cb:
                    await progress_cb(
                        "SOURCE_SCRAPED",
                        f"[{source.source_identifier}] Successfully extracted content from {source.domain}.",
                        {"source_id": source.source_identifier, "status": "scraped"},
                    )

            except TimeoutError as e:
                source.scraping_status = "failed"
                source.extraction_error = f"Fetch timed out: {e}"
                if progress_cb:
                    await progress_cb(
                        "SOURCE_FAILED",
                        f"[{source.source_identifier}] Timed out fetching {source.domain}.",
                        {"source_id": source.source_identifier, "status": "failed"},
                    )
            except Exception as e:
                source.scraping_status = "failed"
                source.extraction_error = f"Scraping failed: {e}"
                if progress_cb:
                    await progress_cb(
                        "SOURCE_FAILED",
                        f"[{source.source_identifier}] Failed to scrape {source.domain}: {e}",
                        {"source_id": source.source_identifier, "status": "failed"},
                    )

        return source


research_pipeline = ResearchScrapingPipeline()

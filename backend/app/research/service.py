import asyncio
import glob
import json
import logging
import os
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import (
    EvidencePassage,
    ResearchJob,
    ResearchJobEvent,
    ResearchSource,
    SearchCandidate,
    utc_now,
)
from app.db.session import SessionLocal
from app.research.discovery import (
    QueryValidationError,
    process_and_select_candidates,
    validate_and_normalize_query,
)
from app.research.evidence import extract_evidence_from_sources
from app.research.pipeline import research_pipeline
from app.research.schemas import (
    ReferenceItem,
    ResearchOverview,
    ResearchResultSchema,
)
from app.research.search import (
    RawSearchResult,
    SearchProviderError,
    SearchProviderRateLimitError,
    SearchProviderTimeoutError,
    SearchProviderUnavailableError,
    get_search_provider,
)
from app.security.rate_limiter import IPRateLimiter

logger = logging.getLogger(__name__)


class ResearchJobQueueFullError(Exception):
    pass


class ResearchServiceShuttingDownError(Exception):
    pass


class ResearchService:
    """
    Coordinates Topic Research jobs: provider search, URL normalization,
    multi-source scraping, deterministic evidence extraction, and results persistence.
    """

    def __init__(self):
        self._subscribers: dict[str, list[asyncio.Queue]] = {}
        self._sub_lock = asyncio.Lock()
        self._queue: asyncio.Queue[tuple[str, str, str, str | None, int, int, str, str] | None] = (
            asyncio.Queue(maxsize=settings.MAX_QUEUE_SIZE)
        )
        self._workers: list[asyncio.Task] = []
        self._is_shutting_down = False
        self._running_tasks: set[asyncio.Task] = set()
        self._cache: dict[str, tuple[datetime, list[RawSearchResult]]] = {}
        self._cache_lock = asyncio.Lock()

    async def start_workers(self):
        if self._workers:
            return
        self._is_shutting_down = False
        for i in range(settings.MAX_CONCURRENT_WORKERS):
            t = asyncio.create_task(self._worker_loop(i), name=f"research-worker-{i}")
            self._workers.append(t)
        logger.info(f"Started {len(self._workers)} research workers.")

    async def _worker_loop(self, worker_id: int):
        while True:
            try:
                item = await self._queue.get()
                if item is None:
                    self._queue.task_done()
                    break

                job_id, query, category, time_range, safesearch, source_limit, mode, client_ip = item
                task = asyncio.current_task()
                if task:
                    self._running_tasks.add(task)

                try:
                    await self.execute_job(
                        job_id=job_id,
                        query=query,
                        category=category,
                        time_range=time_range,
                        safesearch=safesearch,
                        source_limit=source_limit,
                        mode=mode,
                        client_ip=client_ip,
                    )
                except Exception as e:
                    logger.exception(f"Unhandled research exception on job {job_id}: {e}")
                finally:
                    if task:
                        self._running_tasks.discard(task)
                    self._queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Research worker {worker_id} unexpected error: {e}")

    async def shutdown(self):
        self._is_shutting_down = True
        logger.info("Graceful research worker shutdown initiated...")

        for _ in self._workers:
            try:
                self._queue.put_nowait(None)
            except Exception:
                pass

        try:
            await asyncio.wait_for(
                asyncio.gather(*self._workers, return_exceptions=True),
                timeout=settings.GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS,
            )
        except TimeoutError:
            for t in self._workers:
                t.cancel()
            await asyncio.gather(*self._workers, return_exceptions=True)

        self._workers.clear()

        # Mark in-flight research jobs as interrupted
        with SessionLocal() as db:
            interrupted = (
                db.query(ResearchJob)
                .filter(
                    ResearchJob.status.in_(
                        [
                            "pending",
                            "discovering",
                            "validating_sources",
                            "scraping_sources",
                            "extracting_evidence",
                            "preparing_results",
                        ]
                    )
                )
                .all()
            )
            for j in interrupted:
                j.status = "failed"
                j.error_code = "INTERRUPTED_BY_SHUTDOWN"
                j.error_message = "Application was shut down while research job was running."
                j.completed_at = utc_now()
            if interrupted:
                db.commit()

    def recover_interrupted_jobs(self, db: Session) -> int:
        stuck_jobs = (
            db.query(ResearchJob)
            .filter(
                ResearchJob.status.in_(
                    [
                        "pending",
                        "discovering",
                        "validating_sources",
                        "scraping_sources",
                        "extracting_evidence",
                        "preparing_results",
                    ]
                ),
                ResearchJob.completed_at.is_(None),
            )
            .all()
        )
        count = len(stuck_jobs)
        for job in stuck_jobs:
            job.status = "failed"
            job.error_code = "INTERRUPTED_BY_RESTART"
            job.error_message = "Research job was interrupted by a server restart and could not be recovered."
            job.completed_at = utc_now()
        if count > 0:
            db.commit()
            logger.warning(f"[Crash Recovery] Recovered {count} interrupted research jobs.")
        return count

    async def register_listener(self, job_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        async with self._sub_lock:
            if job_id not in self._subscribers:
                self._subscribers[job_id] = []
            self._subscribers[job_id].append(q)
        return q

    async def unregister_listener(self, job_id: str, q: asyncio.Queue):
        async with self._sub_lock:
            if job_id in self._subscribers and q in self._subscribers[job_id]:
                self._subscribers[job_id].remove(q)
                if not self._subscribers[job_id]:
                    del self._subscribers[job_id]

    async def broadcast_event(
        self,
        job_id: str,
        stage: str,
        message: str,
        is_terminal: bool = False,
        payload: dict | None = None,
    ):
        event_dict = {
            "job_id": job_id,
            "stage": stage,
            "message": message,
            "timestamp": datetime.now(UTC).isoformat(),
            "is_terminal": is_terminal,
        }
        if payload:
            event_dict.update(payload)

        try:
            with SessionLocal() as db:
                event_record = ResearchJobEvent(
                    job_id=job_id,
                    stage=stage,
                    message=message[:500],
                )
                db.add(event_record)
                db.commit()
        except Exception as e:
            logger.error(f"Failed to persist research job event: {e}")

        async with self._sub_lock:
            queues = list(self._subscribers.get(job_id, []))

        for q in queues:
            try:
                q.put_nowait(event_dict)
            except Exception:
                pass

    def create_job(
        self,
        db: Session,
        query: str,
        category: str = "general",
        language: str = "all",
        time_range: str | None = None,
        safesearch: int = 1,
        source_limit: int = 8,
        mode: str = "auto",
    ) -> ResearchJob:
        normalized_q = validate_and_normalize_query(query)
        now = utc_now()
        expires = now + timedelta(hours=settings.JOB_TTL_HOURS)

        job = ResearchJob(
            query=query.strip(),
            normalized_query=normalized_q,
            provider=settings.SEARCH_PROVIDER,
            category=category,
            language=language,
            time_range=time_range,
            requested_source_limit=min(max(source_limit, 1), settings.RESEARCH_MAX_SOURCE_LIMIT),
            mode=mode,
            status="pending",
            created_at=now,
            expires_at=expires,
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    async def submit_job(
        self,
        db: Session,
        query: str,
        category: str = "general",
        language: str = "all",
        time_range: str | None = None,
        safesearch: int = 1,
        source_limit: int = 8,
        mode: str = "auto",
        client_ip: str = "127.0.0.1",
    ) -> ResearchJob:
        if self._is_shutting_down:
            raise ResearchServiceShuttingDownError("Server is shutting down. New research jobs cannot be accepted.")

        validate_and_normalize_query(query)

        # Acquire concurrency rate limit slot
        IPRateLimiter.acquire_job_slot_by_ip(client_ip, "research")

        job = self.create_job(
            db=db,
            query=query,
            category=category,
            language=language,
            time_range=time_range,
            safesearch=safesearch,
            source_limit=source_limit,
            mode=mode,
        )

        try:
            self._queue.put_nowait(
                (
                    job.id,
                    job.query,
                    category,
                    time_range,
                    safesearch,
                    job.requested_source_limit,
                    mode,
                    client_ip,
                )
            )
        except asyncio.QueueFull:
            IPRateLimiter.release_job_slot(client_ip, "research")
            job.status = "failed"
            job.error_code = "QUEUE_FULL"
            job.error_message = "Research queue is full. Please try again shortly."
            job.completed_at = utc_now()
            db.commit()
            raise ResearchJobQueueFullError(
                f"Research queue is full ({settings.MAX_QUEUE_SIZE} maximum capacity)."
            )

        return job

    async def _get_cached_search(self, cache_key: str) -> list[RawSearchResult] | None:
        async with self._cache_lock:
            if cache_key in self._cache:
                timestamp, results = self._cache[cache_key]
                if datetime.now(UTC) - timestamp < timedelta(minutes=settings.RESEARCH_CACHE_TTL_MINUTES):
                    return results
                else:
                    del self._cache[cache_key]
        return None

    async def _set_cached_search(self, cache_key: str, results: list[RawSearchResult]):
        async with self._cache_lock:
            self._cache[cache_key] = (datetime.now(UTC), results)

    async def execute_job(
        self,
        job_id: str,
        query: str,
        category: str,
        time_range: str | None,
        safesearch: int,
        source_limit: int,
        mode: str,
        client_ip: str | None = None,
    ):
        start_time = datetime.now(UTC)

        with SessionLocal() as db:
            job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
            if not job or job.status in ("completed", "completed_with_warnings", "failed"):
                if client_ip:
                    IPRateLimiter.release_job_slot(client_ip, "research")
                return
            job.status = "discovering"
            job.started_at = start_time
            db.commit()

        try:
            # 1. Validation & Search Provider Contact
            await self.broadcast_event(
                job_id, "VALIDATING_QUERY", f"Validating research topic '{query}'..."
            )
            provider = get_search_provider()

            await self.broadcast_event(
                job_id,
                "CONTACTING_PROVIDER",
                f"Querying search provider '{settings.SEARCH_PROVIDER}' for candidate sources...",
            )

            # Check search cache
            cache_key = f"{query.lower().strip()}:{category}:{time_range}:{safesearch}"
            raw_candidates = await self._get_cached_search(cache_key)

            if raw_candidates is None:
                raw_candidates = await provider.search(
                    query=query,
                    category=category,
                    time_range=time_range,
                    safesearch=safesearch,
                    limit=settings.RESEARCH_CANDIDATE_LIMIT,
                )
                await self._set_cached_search(cache_key, raw_candidates)

            if not raw_candidates:
                await self._handle_job_failure(
                    job_id, start_time, "NO_SEARCH_RESULTS", f"Search provider returned 0 results for '{query}'."
                )
                return

            await self.broadcast_event(
                job_id,
                "DISCOVERING_RESULTS",
                f"Retrieved {len(raw_candidates)} candidate search results.",
                payload={"candidate_count": len(raw_candidates)},
            )

            # 2. URL Normalization, Deduplication, SSRF Filtering, and Selection
            await self.broadcast_event(
                job_id,
                "DEDUPLICATING_URLS",
                "Normalizing discovered URLs, enforcing SSRF boundaries, and selecting diverse sources...",
            )

            all_candidates, selected_candidates = process_and_select_candidates(
                raw_results=raw_candidates,
                provider_name=settings.SEARCH_PROVIDER,
                source_limit=source_limit,
            )

            if not selected_candidates:
                await self._handle_job_failure(
                    job_id,
                    start_time,
                    "NO_SAFE_SOURCES",
                    "All discovered candidate URLs were disallowed by SSRF security or unreachable.",
                )
                return

            # Persist candidates to database
            with SessionLocal() as db:
                job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
                if job:
                    job.candidates_found = len(all_candidates)
                    job.sources_selected = len(selected_candidates)
                    job.status = "scraping_sources"
                    db.commit()

                for cand in all_candidates:
                    sc = SearchCandidate(
                        research_job_id=job_id,
                        title=cand.title,
                        url=cand.url,
                        normalized_url=cand.normalized_url,
                        domain=cand.domain,
                        snippet=cand.snippet,
                        provider=cand.provider,
                        source_engine=cand.source_engine,
                        original_rank=cand.original_rank,
                        language=cand.language,
                        published_at=cand.published_at,
                        is_selected=1 if cand.is_selected else 0,
                    )
                    db.add(sc)
                db.commit()

            # 3. Source Scraping Pipeline
            await self.broadcast_event(
                job_id,
                "SCRAPING_SOURCES",
                f"Scraping {len(selected_candidates)} selected sources with static/browser engines...",
                payload={"sources_selected": len(selected_candidates)},
            )

            async def progress_cb(stage: str, msg: str, payload_data: dict | None = None):
                await self.broadcast_event(job_id, stage, msg, payload=payload_data)

            scraped_sources = await research_pipeline.scrape_sources(
                job_id=job_id,
                candidates=selected_candidates,
                mode=mode,
                progress_cb=progress_cb,
            )

            # Count scraping outcomes
            success_count = sum(1 for s in scraped_sources if s.scraping_status == "scraped")
            restricted_count = sum(1 for s in scraped_sources if s.scraping_status == "robots_disallowed")
            failed_count = sum(1 for s in scraped_sources if s.scraping_status == "failed")

            # 4. Evidence Extraction & Relevance Scoring
            await self.broadcast_event(
                job_id,
                "EXTRACTING_EVIDENCE",
                "Analyzing extracted text paragraphs, scoring topic relevance, and generating citations...",
            )

            all_evidence, findings = extract_evidence_from_sources(
                query=query,
                sources=scraped_sources,
            )

            # 5. Persist Sources and Evidence into DB
            with SessionLocal() as db:
                source_db_map: dict[str, int] = {}
                for src in scraped_sources:
                    rs = ResearchSource(
                        research_job_id=job_id,
                        source_identifier=src.source_identifier,
                        title=src.title,
                        original_url=src.original_url,
                        final_url=src.final_url,
                        canonical_url=src.canonical_url,
                        domain=src.domain,
                        author=src.author,
                        published_at=src.published_at,
                        search_provider=src.search_provider,
                        original_rank=src.original_rank,
                        search_snippet=src.search_snippet,
                        scraping_status=src.scraping_status,
                        extraction_method=src.extraction_method,
                        robots_decision=src.robots_decision,
                        http_status=src.http_status,
                        extraction_error=src.extraction_error,
                        extracted_data=json.dumps(src.extracted_data, default=str) if src.extracted_data else None,
                    )
                    db.add(rs)
                    db.flush()
                    source_db_map[src.source_identifier] = rs.id

                for ev in all_evidence:
                    db_ev = EvidencePassage(
                        research_job_id=job_id,
                        source_id=source_db_map.get(ev.citation_identifier),
                        citation_identifier=ev.citation_identifier,
                        passage_text=ev.passage_text,
                        relevance_score=int(ev.relevance_score * 100),
                        section_heading=ev.section_heading,
                        paragraph_index=ev.paragraph_index,
                    )
                    db.add(db_ev)
                db.commit()

            # 6. Build References
            references: list[ReferenceItem] = []
            for s in scraped_sources:
                references.append(
                    ReferenceItem(
                        citation_identifier=s.source_identifier,
                        title=s.title,
                        url=s.final_url or s.original_url,
                        domain=s.domain,
                        published_at=s.published_at,
                        scraping_status=s.scraping_status,
                        provider_rank=s.original_rank,
                    )
                )

            end_time = datetime.now(UTC)
            duration_ms = int((end_time - start_time).total_seconds() * 1000)

            overview = ResearchOverview(
                query=query,
                normalized_query=validate_and_normalize_query(query),
                provider=settings.SEARCH_PROVIDER,
                category=category,
                language="all",
                time_range=time_range,
                candidates_found=len(all_candidates),
                unique_candidates=len(all_candidates),
                sources_selected=len(selected_candidates),
                sources_scraped=success_count,
                sources_restricted=restricted_count,
                sources_failed=failed_count,
                evidence_count=len(all_evidence),
                created_at=start_time,
                completed_at=end_time,
                duration_ms=duration_ms,
            )

            result_schema = ResearchResultSchema(
                job_id=job_id,
                query=query,
                overview=overview,
                findings=findings,
                sources=scraped_sources,
                candidates=all_candidates,
                references=references,
            )

            serialized_result = result_schema.model_dump_json()

            final_status = "completed"
            if success_count == 0:
                final_status = "failed"
            elif failed_count > 0 or restricted_count > 0:
                final_status = "completed_with_warnings"

            with SessionLocal() as db:
                job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
                if job:
                    job.status = final_status
                    job.sources_scraped = success_count
                    job.sources_failed = failed_count
                    job.duration_ms = duration_ms
                    job.completed_at = end_time
                    job.result_data = serialized_result
                    if final_status == "failed":
                        job.error_code = "ALL_SOURCES_FAILED"
                        job.error_message = "All selected sources failed or were blocked."
                    db.commit()

            await self.broadcast_event(
                job_id,
                "READY" if final_status != "failed" else "FAILED",
                f"Topic research finished ({final_status}). {success_count}/{len(selected_candidates)} sources scraped.",
                is_terminal=True,
                payload={
                    "status": final_status,
                    "sources_scraped": success_count,
                    "sources_selected": len(selected_candidates),
                    "duration_ms": duration_ms,
                },
            )

        except SearchProviderRateLimitError as e:
            await self._handle_job_failure(job_id, start_time, "SEARCH_RATE_LIMIT", str(e))
        except SearchProviderTimeoutError as e:
            await self._handle_job_failure(job_id, start_time, "SEARCH_TIMEOUT", str(e))
        except SearchProviderUnavailableError as e:
            await self._handle_job_failure(job_id, start_time, "SEARCH_UNAVAILABLE", str(e))
        except SearchProviderError as e:
            await self._handle_job_failure(job_id, start_time, "SEARCH_ERROR", str(e))
        except QueryValidationError as e:
            await self._handle_job_failure(job_id, start_time, "INVALID_QUERY", str(e))
        except Exception as e:
            await self._handle_job_failure(job_id, start_time, "RESEARCH_FAILED", f"Unexpected failure: {e}")
        finally:
            if client_ip:
                IPRateLimiter.release_job_slot(client_ip, "research")

    async def _handle_job_failure(self, job_id: str, start_time: datetime, code: str, message: str):
        end_time = datetime.now(UTC)
        duration_ms = int((end_time - start_time).total_seconds() * 1000)

        with SessionLocal() as db:
            job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
            if job:
                job.status = "failed"
                job.error_code = code
                job.error_message = message
                job.duration_ms = duration_ms
                job.completed_at = end_time
                db.commit()

        self._cleanup_temp_files(job_id)

        await self.broadcast_event(
            job_id,
            "FAILED",
            message,
            is_terminal=True,
            payload={"status": "failed", "error_code": code, "error_message": message},
        )

    def _cleanup_temp_files(self, job_id: str):
        try:
            pattern = os.path.join(settings.EXPORT_DIR, f"*{job_id}*")
            for fpath in glob.glob(pattern):
                try:
                    os.remove(fpath)
                except Exception:
                    pass
        except Exception:
            pass

    def delete_job(self, db: Session, job_id: str) -> bool:
        job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
        if not job:
            return False
        db.delete(job)
        db.commit()
        self._cleanup_temp_files(job_id)
        return True

    def purge_expired(self, db: Session) -> int:
        now = utc_now()
        expired_jobs = (
            db.query(ResearchJob)
            .filter(
                ResearchJob.expires_at < now,
                ResearchJob.status.in_(["completed", "completed_with_warnings", "failed"]),
            )
            .all()
        )
        count = len(expired_jobs)
        for job in expired_jobs:
            self._cleanup_temp_files(job.id)
            db.delete(job)
        if count > 0:
            db.commit()
        return count


research_service = ResearchService()

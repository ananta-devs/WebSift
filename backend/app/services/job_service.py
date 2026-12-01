import asyncio
import glob
import logging
import os
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Job, JobEvent, utc_now
from app.db.session import SessionLocal
from app.engine.router import scraping_router
from app.extractors.pipeline import ExtractionPipeline
from app.schemas.result import ScrapingResult
from app.security.rate_limiter import IPRateLimiter
from app.security.robots import RobotsDisallowedError, robots_checker
from app.security.ssrf import SSRFSecurityError, validate_and_normalize_url

logger = logging.getLogger(__name__)


class JobQueueFullError(Exception):
    """Raised when the internal job queue exceeds its capacity limit."""

    pass


class ServiceShuttingDownError(Exception):
    """Raised when a job is submitted while the service is performing graceful shutdown."""

    pass


class JobService:
    """
    Coordinates job lifecycle, state persistence, bounded worker execution,
    SSE streaming, graceful shutdown, and crash recovery.
    """

    def __init__(self):
        self._subscribers: dict[str, list[asyncio.Queue]] = {}
        self._sub_lock = asyncio.Lock()
        self._queue: asyncio.Queue[tuple[str, str, str, str, str] | None] = asyncio.Queue(
            maxsize=settings.MAX_QUEUE_SIZE
        )
        self._workers: list[asyncio.Task] = []
        self._is_shutting_down = False
        self._running_tasks: set[asyncio.Task] = set()

    async def start_workers(self):
        """Initializes the background worker pool."""
        if self._workers:
            return
        self._is_shutting_down = False
        for i in range(settings.MAX_CONCURRENT_WORKERS):
            t = asyncio.create_task(self._worker_loop(i), name=f"scraper-worker-{i}")
            self._workers.append(t)
        logger.info(f"Started {len(self._workers)} background scraping workers (bounded queue={settings.MAX_QUEUE_SIZE}).")

    async def _worker_loop(self, worker_id: int):
        """Worker loop processing jobs from the bounded queue."""
        logger.debug(f"Worker {worker_id} started.")
        while True:
            try:
                item = await self._queue.get()
                if item is None:
                    # Sentinel received, gracefully exit
                    self._queue.task_done()
                    break

                job_id, url, mode, client_ip, domain = item
                task = asyncio.current_task()
                if task:
                    self._running_tasks.add(task)

                try:
                    await self.execute_job(job_id, url, mode, client_ip, domain)
                except Exception as e:
                    logger.exception(f"Unhandled worker exception on job {job_id}: {e}")
                finally:
                    if task:
                        self._running_tasks.discard(task)
                    self._queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker {worker_id} unexpected error: {e}")

    async def shutdown(self):
        """Gracefully drains the queue and shuts down workers within configured timeout."""
        self._is_shutting_down = True
        logger.info("Graceful worker shutdown initiated...")

        # Push termination sentinels
        for _ in self._workers:
            try:
                self._queue.put_nowait(None)
            except (asyncio.QueueFull, Exception):
                pass

        # Wait for workers to finish current items
        try:
            await asyncio.wait_for(
                asyncio.gather(*self._workers, return_exceptions=True),
                timeout=settings.GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS,
            )
        except TimeoutError:
            logger.warning("Graceful worker shutdown timed out. Cancelling remaining worker tasks...")
            for t in self._workers:
                t.cancel()
            await asyncio.gather(*self._workers, return_exceptions=True)

        self._workers.clear()

        # Mark any remaining running jobs in DB as interrupted
        with SessionLocal() as db:
            interrupted = (
                db.query(Job)
                .filter(Job.status.in_(["running", "validating", "fetching", "rendering", "extracting"]))
                .all()
            )
            for j in interrupted:
                j.status = "failed"
                j.error_code = "INTERRUPTED_BY_SHUTDOWN"
                j.error_message = "Application was shut down while job was running."
                j.completed_at = utc_now()
            if interrupted:
                db.commit()
                logger.info(f"Marked {len(interrupted)} running jobs as INTERRUPTED_BY_SHUTDOWN.")

    def recover_interrupted_jobs(self, db: Session) -> int:
        """
        On startup, identifies jobs stuck in active states from an earlier unclean shutdown
        and transitions them to failed to maintain state consistency.
        """
        stuck_jobs = (
            db.query(Job)
            .filter(
                Job.status.in_(["running", "validating", "fetching", "rendering", "extracting", "pending"]),
                Job.completed_at.is_(None),
            )
            .all()
        )
        count = len(stuck_jobs)
        for job in stuck_jobs:
            job.status = "failed"
            job.error_code = "INTERRUPTED_BY_RESTART"
            job.error_message = "Job was interrupted by a previous server restart and could not be recovered."
            job.completed_at = utc_now()
        if count > 0:
            db.commit()
            logger.warning(f"[Crash Recovery] Recovered {count} interrupted jobs stuck from previous run.")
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
        self, job_id: str, stage: str, message: str, is_terminal: bool = False, payload: dict | None = None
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
                event_record = JobEvent(
                    job_id=job_id,
                    stage=stage,
                    message=message[:500],
                )
                db.add(event_record)
                db.commit()
        except Exception as e:
            logger.error(f"Failed to persist job event: {e}")

        async with self._sub_lock:
            queues = list(self._subscribers.get(job_id, []))

        for q in queues:
            try:
                q.put_nowait(event_dict)
            except Exception:
                pass

    def create_job(self, db: Session, url: str, mode: str = "auto") -> Job:
        """Persists a new job in the database with validated URL."""
        normalized_url = validate_and_normalize_url(url)
        now = utc_now()
        expires = now + timedelta(hours=settings.JOB_TTL_HOURS)

        job = Job(
            url=normalized_url,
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
        self, db: Session, url: str, mode: str = "auto", client_ip: str = "127.0.0.1"
    ) -> Job:
        """Validates, creates, and enqueues a job into the bounded worker queue."""
        if self._is_shutting_down:
            raise ServiceShuttingDownError("Server is shutting down. New jobs cannot be accepted.")

        normalized_url = validate_and_normalize_url(url)
        parsed = urlparse(normalized_url)
        domain = parsed.netloc.split(":")[0]

        # Acquire concurrency rate limit slot
        IPRateLimiter.acquire_job_slot_by_ip(client_ip, domain)

        job = self.create_job(db=db, url=normalized_url, mode=mode)

        try:
            self._queue.put_nowait((job.id, normalized_url, mode, client_ip, domain))
        except asyncio.QueueFull:
            IPRateLimiter.release_job_slot(client_ip, domain)
            job.status = "failed"
            job.error_code = "QUEUE_FULL"
            job.error_message = "Job queue is full. Please try again shortly."
            job.completed_at = utc_now()
            db.commit()
            raise JobQueueFullError(
                f"Job queue is full ({settings.MAX_QUEUE_SIZE} maximum capacity). Please retry later."
            )

        return job

    async def execute_job(
        self,
        job_id: str,
        url: str,
        mode: str,
        client_ip: str | None = None,
        domain: str | None = None,
    ):
        """Executes the full scraping pipeline for a job."""
        start_time = datetime.now(UTC)

        with SessionLocal() as db:
            job = db.query(Job).filter(Job.id == job_id).first()
            if not job or job.status in ("completed", "failed"):
                # Prevent duplicated execution
                if client_ip:
                    IPRateLimiter.release_job_slot(client_ip, domain)
                return
            job.status = "running"
            job.started_at = start_time
            db.commit()

        try:
            # 1. Validating
            await self.broadcast_event(
                job_id, "VALIDATING_URL", "Validating destination and enforcing security boundaries..."
            )

            # 2. Robots.txt
            await self.broadcast_event(job_id, "CHECKING_ROBOTS", "Evaluating robots.txt policy (RFC 9309)...")
            allowed, robots_decision, robots_msg = await robots_checker.check_url_allowed(url)
            if not allowed:
                raise RobotsDisallowedError(f"Scraping halted by robots.txt policy: {robots_msg}")

            # 3. Fetching / Rendering
            async def progress_cb(stage: str, msg: str):
                await self.broadcast_event(job_id, stage, msg)

            raw_result = await scraping_router.fetch(url, mode=mode, progress_callback=progress_cb)

            if raw_result.status_code >= 400:
                raw_result.warnings.append(f"Remote server responded with error HTTP status {raw_result.status_code}.")

            # 4. Extracting
            await self.broadcast_event(
                job_id, "EXTRACTING_DATA", "Extracting text, headings, links, images, tables, and metadata..."
            )
            scraping_result: ScrapingResult = ExtractionPipeline.process(
                job_id=job_id,
                raw=raw_result,
                robots_decision=robots_decision,
            )

            # 5. Normalizing & Persisting
            await self.broadcast_event(job_id, "NORMALIZING_RESULTS", "Normalizing schema and calculating metrics...")

            end_time = datetime.now(UTC)
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            serialized_result = scraping_result.model_dump_json()

            with SessionLocal() as db:
                job = db.query(Job).filter(Job.id == job_id).first()
                if job:
                    job.status = "completed"
                    job.http_status = raw_result.status_code
                    job.duration_ms = duration_ms
                    job.completed_at = end_time
                    job.result_data = serialized_result
                    db.commit()

            await self.broadcast_event(
                job_id,
                "READY",
                "Scraping completed successfully.",
                is_terminal=True,
                payload={"status": "completed", "http_status": raw_result.status_code, "duration_ms": duration_ms},
            )

        except RobotsDisallowedError as e:
            await self._handle_job_failure(job_id, start_time, "ROBOTS_DISALLOWED", str(e))
        except SSRFSecurityError as e:
            await self._handle_job_failure(job_id, start_time, "SSRF_BLOCKED", str(e))
        except TimeoutError as e:
            await self._handle_job_failure(job_id, start_time, "TIMEOUT", str(e))
        except Exception as e:
            await self._handle_job_failure(job_id, start_time, "SCRAPE_FAILED", f"Extraction error: {e}")
        finally:
            if client_ip:
                IPRateLimiter.release_job_slot(client_ip, domain)

    async def _handle_job_failure(self, job_id: str, start_time: datetime, code: str, message: str):
        end_time = datetime.now(UTC)
        duration_ms = int((end_time - start_time).total_seconds() * 1000)

        with SessionLocal() as db:
            job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.status = "failed"
                job.error_code = code
                job.error_message = message
                job.duration_ms = duration_ms
                job.completed_at = end_time
                db.commit()

        # Clean up any leftover temporary files
        self._cleanup_temp_files(job_id)

        await self.broadcast_event(
            job_id,
            "FAILED",
            message,
            is_terminal=True,
            payload={"status": "failed", "error_code": code, "error_message": message},
        )

    def _cleanup_temp_files(self, job_id: str):
        """Cleans up temporary export files associated with a job."""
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
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return False
        db.delete(job)
        db.commit()
        self._cleanup_temp_files(job_id)
        return True

    def purge_expired(self, db: Session) -> int:
        """Purges expired jobs that are in terminal states (completed or failed)."""
        now = utc_now()
        expired_jobs = (
            db.query(Job)
            .filter(
                Job.expires_at < now,
                Job.status.in_(["completed", "failed"]),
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


job_service = JobService()

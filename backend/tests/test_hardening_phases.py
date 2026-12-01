import asyncio
import os
from datetime import timedelta
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import settings
from app.db.models import Job, utc_now
from app.db.session import SessionLocal, engine
from app.main import app
from app.security.rate_limiter import IPRateLimiter
from app.services.job_service import JobQueueFullError, job_service
from tests.test_exporters import get_mock_scraping_result

client = TestClient(app)


# =========================================================================
# Phase 2: Rate Limiting Tests
# =========================================================================


def test_ip_rate_limiting_enforcement():
    IPRateLimiter.reset()

    # Artificially set a low limit for testing
    orig_limit = settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE
    settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE = 3
    try:
        # 3 requests succeed
        for _ in range(3):
            resp = client.post("/api/v1/jobs", json={"url": "https://example.com/test", "mode": "static"})
            assert resp.status_code == 201

        # 4th request hits 429
        resp = client.post("/api/v1/jobs", json={"url": "https://example.com/test", "mode": "static"})
        assert resp.status_code == 429
        assert "Retry-After" in resp.headers
        assert int(resp.headers["Retry-After"]) >= 1
        assert "rate limit exceeded" in resp.json()["detail"].lower()
    finally:
        settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE = orig_limit
        IPRateLimiter.reset()


def test_spoofed_forwarded_for_header_ignored():
    IPRateLimiter.reset()
    orig_limit = settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE
    orig_trusted = settings.TRUSTED_PROXIES
    # Set trusted proxies to empty list so 127.0.0.1 is NOT trusted
    settings.TRUSTED_PROXIES = ["10.0.0.1"]
    settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE = 2
    try:
        # Attacker tries to spoof client IP by varying X-Forwarded-For
        resp1 = client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test", "mode": "static"},
            headers={"X-Forwarded-For": "1.1.1.1"},
        )
        assert resp1.status_code == 201

        resp2 = client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test", "mode": "static"},
            headers={"X-Forwarded-For": "2.2.2.2"},
        )
        assert resp2.status_code == 201

        # 3rd request should fail because client host (testclient direct) is rate-limited, ignoring spoofed header
        resp3 = client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test", "mode": "static"},
            headers={"X-Forwarded-For": "3.3.3.3"},
        )
        assert resp3.status_code == 429
    finally:
        settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE = orig_limit
        settings.TRUSTED_PROXIES = orig_trusted
        IPRateLimiter.reset()


def test_trusted_proxy_forwarded_for_honored():
    IPRateLimiter.reset()
    orig_limit = settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE
    orig_trusted = settings.TRUSTED_PROXIES
    # Trust testclient direct IP
    settings.TRUSTED_PROXIES = ["testclient", "127.0.0.1"]
    settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE = 2
    try:
        # Requests from client A
        client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test", "mode": "static"},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )
        client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test", "mode": "static"},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )

        # 3rd request from client A hits 429
        resp_a = client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test", "mode": "static"},
            headers={"X-Forwarded-For": "203.0.113.10"},
        )
        assert resp_a.status_code == 429

        # Request from client B succeeds because it's a separate IP from trusted proxy
        resp_b = client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test", "mode": "static"},
            headers={"X-Forwarded-For": "203.0.113.20"},
        )
        assert resp_b.status_code == 201
    finally:
        settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE = orig_limit
        settings.TRUSTED_PROXIES = orig_trusted
        IPRateLimiter.reset()


def test_concurrent_jobs_limit_rejection():
    IPRateLimiter.reset()
    orig_max = settings.MAX_CONCURRENT_JOBS
    settings.MAX_CONCURRENT_JOBS = 2
    try:
        # Fill active job slots
        IPRateLimiter.acquire_job_slot_by_ip("192.0.2.1")
        IPRateLimiter.acquire_job_slot_by_ip("192.0.2.1")

        with pytest.raises(Exception) as exc:
            IPRateLimiter.acquire_job_slot_by_ip("192.0.2.1")
        assert "Maximum concurrent jobs" in str(exc.value)

        # Release slot
        IPRateLimiter.release_job_slot("192.0.2.1")
        # Should now succeed
        IPRateLimiter.acquire_job_slot_by_ip("192.0.2.1")
    finally:
        settings.MAX_CONCURRENT_JOBS = orig_max
        IPRateLimiter.reset()


# =========================================================================
# Phase 4: SQLite Reliability Tests
# =========================================================================


def test_sqlite_wal_mode_and_pragma():
    with engine.connect() as conn:
        res = conn.execute(text("PRAGMA journal_mode;")).scalar()
        # In SQLite, WAL or memory mode should be active
        assert str(res).lower() in ("wal", "memory")

        timeout = conn.execute(text("PRAGMA busy_timeout;")).scalar()
        assert int(timeout) >= 5000


def test_concurrent_db_reads_and_writes():
    # Insert completed job record
    job_res = get_mock_scraping_result()
    with SessionLocal() as db:
        job = Job(
            id=job_res.job_id,
            url=job_res.page_info.requested_url,
            mode="static",
            status="completed",
            http_status=200,
            duration_ms=500,
            result_data=job_res.model_dump_json(),
            created_at=utc_now(),
            expires_at=utc_now() + timedelta(hours=24),
        )
        db.merge(job)
        db.commit()

    # Simulate simultaneous reads and updates across multiple sessions
    def read_job():
        with SessionLocal() as db:
            j = db.query(Job).filter(Job.id == job_res.job_id).first()
            assert j is not None
            assert j.status == "completed"

    def write_job(index):
        with SessionLocal() as db:
            new_job = Job(
                url=f"https://example.com/concurrent-{index}",
                mode="static",
                status="pending",
                expires_at=utc_now() + timedelta(hours=24),
            )
            db.add(new_job)
            db.commit()

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = []
        for i in range(15):
            futures.append(pool.submit(read_job))
            futures.append(pool.submit(write_job, i))
        for f in concurrent.futures.as_completed(futures):
            f.result()  # Should not raise SQLite locked errors


# =========================================================================
# Phase 5: Job Recovery and Worker Reliability Tests
# =========================================================================


def test_crash_recovery_marks_stuck_jobs():
    with SessionLocal() as db:
        stuck_job = Job(
            id="stuck-job-test-1",
            url="https://example.com/stuck",
            mode="static",
            status="running",
            expires_at=utc_now(),
        )
        db.merge(stuck_job)
        db.commit()

        # Run recovery
        recovered_count = job_service.recover_interrupted_jobs(db)
        assert recovered_count >= 1

        # Check job status is transitioned to failed with proper code
        updated = db.query(Job).filter(Job.id == "stuck-job-test-1").first()
        assert updated.status == "failed"
        assert updated.error_code == "INTERRUPTED_BY_RESTART"
        assert updated.completed_at is not None


def test_purge_expired_preserves_active_jobs():
    with SessionLocal() as db:
        from datetime import timedelta
        # Expired active job (e.g. still running)
        running_job = Job(
            id="active-running-job",
            url="https://example.com/running",
            mode="static",
            status="running",
            expires_at=utc_now() - timedelta(hours=1),
        )
        # Expired completed job
        expired_completed = Job(
            id="expired-completed-job",
            url="https://example.com/done",
            mode="static",
            status="completed",
            expires_at=utc_now() - timedelta(hours=1),
        )
        db.merge(running_job)
        db.merge(expired_completed)
        db.commit()

        # Purge
        job_service.purge_expired(db)

        # Active job must NOT be deleted
        still_running = db.query(Job).filter(Job.id == "active-running-job").first()
        assert still_running is not None
        assert still_running.status == "running"

        # Completed expired job should be purged
        purged = db.query(Job).filter(Job.id == "expired-completed-job").first()
        assert purged is None


@pytest.mark.asyncio
async def test_bounded_queue_rejection():
    # Test queue full behavior
    with SessionLocal() as db:
        with patch.object(job_service._queue, "put_nowait", side_effect=asyncio.QueueFull):
            with pytest.raises(JobQueueFullError):
                await job_service.submit_job(db=db, url="https://example.com/test-queue", mode="static")


def test_temporary_files_cleanup_on_delete():
    # Create dummy export file in EXPORT_DIR
    dummy_job_id = "test-cleanup-job-id"
    test_file = os.path.join(settings.EXPORT_DIR, f"websift-{dummy_job_id}.json")
    with open(test_file, "w") as f:
        f.write('{"test": true}')
    assert os.path.exists(test_file)

    with SessionLocal() as db:
        job = Job(
            id=dummy_job_id,
            url="https://example.com/cleanup",
            mode="static",
            status="completed",
            expires_at=utc_now(),
        )
        db.merge(job)
        db.commit()

        # Delete job
        job_service.delete_job(db, dummy_job_id)

        # File should have been cleaned up
    assert not os.path.exists(test_file)


def test_cidr_trusted_proxy_matching():
    IPRateLimiter.reset()
    orig_trusted = settings.TRUSTED_PROXIES
    settings.TRUSTED_PROXIES = ["172.16.0.0/12", "10.0.0.0/8"]
    try:
        # 172.18.0.5 is within 172.16.0.0/12 (Docker bridge network)
        assert IPRateLimiter.is_trusted_proxy("172.18.0.5") is True
        # 10.254.1.1 is within 10.0.0.0/8
        assert IPRateLimiter.is_trusted_proxy("10.254.1.1") is True
        # 192.168.1.1 is NOT in trusted proxies
        assert IPRateLimiter.is_trusted_proxy("192.168.1.1") is False
    finally:
        settings.TRUSTED_PROXIES = orig_trusted
        IPRateLimiter.reset()


def test_x_real_ip_prioritized_over_spoofed_forwarded_for():
    IPRateLimiter.reset()
    orig_trusted = settings.TRUSTED_PROXIES
    settings.TRUSTED_PROXIES = ["testclient", "127.0.0.1"]
    try:
        # When trusted proxy sends both X-Real-IP and X-Forwarded-For
        resp = client.post(
            "/api/v1/jobs",
            json={"url": "https://example.com/test-real-ip", "mode": "static"},
            headers={
                "X-Real-IP": "198.51.100.55",
                "X-Forwarded-For": "spoofed.attacker.ip, 198.51.100.55",
            },
        )
        assert resp.status_code == 201
        # The client IP tracked should be X-Real-IP
        assert IPRateLimiter._active_jobs["198.51.100.55"] == 1
    finally:
        settings.TRUSTED_PROXIES = orig_trusted
        IPRateLimiter.reset()


def test_domain_concurrency_limiting():
    IPRateLimiter.reset()
    orig_domain_limit = settings.MAX_CONCURRENT_PER_DOMAIN
    settings.MAX_CONCURRENT_PER_DOMAIN = 2
    try:
        # Acquire 2 slots for example.com
        IPRateLimiter.acquire_job_slot_by_ip("192.0.2.1", "example.com")
        IPRateLimiter.acquire_job_slot_by_ip("192.0.2.2", "example.com")

        # 3rd slot for same domain should fail with 429
        with pytest.raises(Exception) as exc:
            IPRateLimiter.acquire_job_slot_by_ip("192.0.2.3", "example.com")
        assert "Maximum concurrent jobs" in str(exc.value)
        assert "domain 'example.com'" in str(exc.value)

        # Release one slot
        IPRateLimiter.release_job_slot("192.0.2.1", "example.com")
        # Should now succeed
        IPRateLimiter.acquire_job_slot_by_ip("192.0.2.3", "example.com")
    finally:
        settings.MAX_CONCURRENT_PER_DOMAIN = orig_domain_limit
        IPRateLimiter.reset()


def test_pydantic_settings_comma_separated_env():
    from app.config import Settings
    s = Settings(
        TRUSTED_PROXIES="127.0.0.1,::1,172.16.0.0/12",
        ALLOW_ORIGINS="http://localhost:3000,http://example.com",
        ALLOWED_OUTBOUND_PORTS="80,443,8080",
    )
    assert s.TRUSTED_PROXIES == ["127.0.0.1", "::1", "172.16.0.0/12"]
    assert s.ALLOW_ORIGINS == ["http://localhost:3000", "http://example.com"]
    assert s.ALLOWED_OUTBOUND_PORTS == [80, 443, 8080]


def test_outbound_port_policy_enforcement():
    from app.config import Settings
    from app.security.proxy import is_port_allowed
    from app.security.ssrf import SSRFSecurityError, validate_and_normalize_url

    # Verify default Settings strictly enforces [80, 443]
    default_settings = Settings()
    assert default_settings.ALLOWED_OUTBOUND_PORTS == [80, 443]

    orig = settings.ALLOWED_OUTBOUND_PORTS
    try:
        settings.ALLOWED_OUTBOUND_PORTS = [80, 443]
        # 80 and 443 should pass
        assert validate_and_normalize_url("http://example.com:80/path")
        assert validate_and_normalize_url("https://example.com:443/path")
        allowed, _ = is_port_allowed(80)
        assert allowed
        allowed, _ = is_port_allowed(443)
        assert allowed

        # Alternative ports must fail when not explicitly permitted
        for port in (8080, 8443, 8000, 3000):
            with pytest.raises(SSRFSecurityError) as exc_info:
                validate_and_normalize_url(f"http://example.com:{port}/")
            assert f"Destination port {port} is prohibited" in str(exc_info.value)
            allowed, _ = is_port_allowed(port)
            assert not allowed
    finally:
        settings.ALLOWED_OUTBOUND_PORTS = orig


def test_single_worker_setting():
    assert settings.WORKERS == 1
    assert settings.VERSION in ("1.2.1", "1.3.0")


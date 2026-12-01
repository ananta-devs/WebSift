import io
import json
import zipfile
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import openpyxl
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db.models import Job, utc_now
from app.db.session import SessionLocal
from app.main import app
from app.security.rate_limiter import IPRateLimiter
from app.services.job_service import job_service
from tests.fixtures.controlled_server import ControlledFixtureServer
from tests.test_controlled_e2e import allow_loopback_for_fixtures
from tests.test_exporters import get_mock_scraping_result

client = TestClient(app)


@pytest.fixture(scope="module")
def fixture_server():
    server = ControlledFixtureServer()
    server.start()
    from app.config import settings
    orig_ports = list(settings.ALLOWED_OUTBOUND_PORTS) if isinstance(settings.ALLOWED_OUTBOUND_PORTS, list) else []
    if server.port not in settings.ALLOWED_OUTBOUND_PORTS:
        settings.ALLOWED_OUTBOUND_PORTS.append(server.port)
    yield server
    settings.ALLOWED_OUTBOUND_PORTS = orig_ports
    server.stop()


# =========================================================================
# Complete 21-Step User Workflow Test
# =========================================================================


@pytest.mark.asyncio
async def test_complete_21_step_user_workflow(fixture_server):
    """
    Validates the end-to-end user workflow:
    1. Open WebSift (health check)
    2. Enter URL & 3. Select auto mode & 4. Submit scraping job
    5. Receive progress updates & 6. Wait for completion
    7. Results dashboard & 8-14. Inspect text, headings, links, images, tables, metadata, structured
    15-19. Download JSON, CSV, Excel, PDF, ZIP
    20. Verify downloaded content
    21. Delete the scraping job
    """
    IPRateLimiter.reset()

    # Step 1: Open WebSift / Verify backend healthy
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "healthy"

    # Step 2-4: Enter URL, select automatic mode, submit scraping job
    target_url = f"http://127.0.0.1:{fixture_server.port}/json-ld-page"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        # Create job
        submit_resp = client.post(
            "/api/v1/jobs",
            json={"url": target_url, "mode": "auto"},
        )
        assert submit_resp.status_code == 201
        job_data = submit_resp.json()
        job_id = job_data["id"]
        assert job_data["url"] == target_url

        # Step 5: Receive real progress updates (stream events)
        # Execute job with loopback allowed for fixture
        await job_service.execute_job(job_id, target_url, "auto")

        # Step 6: Verify completion status
        status_resp = client.get(f"/api/v1/jobs/{job_id}")
        assert status_resp.status_code == 200
        assert status_resp.json()["status"] == "completed"

        # Step 7: Open results dashboard (fetch result payload)
        result_resp = client.get(f"/api/v1/jobs/{job_id}/result")
        assert result_resp.status_code == 200
        result = result_resp.json()

        # Step 8: Inspect extracted text
        assert "text" in result
        assert len(result["text"]["paragraphs"]) >= 1

        # Step 9: Inspect headings
        assert "headings" in result
        assert len(result["headings"]) >= 1

        # Step 10: Inspect links
        assert "links" in result

        # Step 11: Inspect images
        assert "images" in result

        # Step 12: Inspect tables
        assert "tables" in result

        # Step 13: Inspect metadata
        assert "metadata" in result
        assert result["page_info"]["title"] != ""

        # Step 14: Inspect JSON-LD structured data
        assert "structured_data" in result
        assert len(result["structured_data"]) >= 1
        assert result["structured_data"][0].get("@type") in ("Product", "Organization", "Article")

        # Step 15: Download JSON
        dl_json = client.get(f"/api/v1/jobs/{job_id}/download/json")
        assert dl_json.status_code == 200
        assert "application/json" in dl_json.headers["content-type"]
        parsed_json = json.loads(dl_json.content)
        assert parsed_json["job_id"] == job_id

        # Step 16: Download CSV bundle
        dl_csv = client.get(f"/api/v1/jobs/{job_id}/download/csv")
        assert dl_csv.status_code == 200
        assert "zip" in dl_csv.headers["content-type"]
        with zipfile.ZipFile(io.BytesIO(dl_csv.content)) as zf:
            assert "headings.csv" in zf.namelist()
            assert "text_paragraphs.csv" in zf.namelist() or "paragraphs.csv" in zf.namelist()

        # Step 17: Download Excel XLSX
        dl_xlsx = client.get(f"/api/v1/jobs/{job_id}/download/xlsx")
        assert dl_xlsx.status_code == 200
        wb = openpyxl.load_workbook(io.BytesIO(dl_xlsx.content))
        assert "Overview" in wb.sheetnames

        # Step 18: Download PDF
        dl_pdf = client.get(f"/api/v1/jobs/{job_id}/download/pdf")
        assert dl_pdf.status_code == 200
        assert dl_pdf.content.startswith(b"%PDF")

        # Step 19: Download Complete ZIP
        dl_zip = client.get(f"/api/v1/jobs/{job_id}/download/zip")
        assert dl_zip.status_code == 200
        with zipfile.ZipFile(io.BytesIO(dl_zip.content)) as zf:
            names = zf.namelist()
            assert any(n.endswith(".json") for n in names)
            assert any(n.endswith(".xlsx") for n in names)
            assert any(n.endswith(".pdf") for n in names)

        # Step 20: Content verification
        assert len(dl_json.content) > 100
        assert len(dl_zip.content) > 1000

        # Step 21: Delete the scraping job
        del_resp = client.delete(f"/api/v1/jobs/{job_id}")
        assert del_resp.status_code == 200

        # Verify job is gone
        assert client.get(f"/api/v1/jobs/{job_id}").status_code == 404


# =========================================================================
# Negative & Edge Case Tests
# =========================================================================


def test_invalid_url_rejection():
    # Bad scheme
    resp = client.post("/api/v1/jobs", json={"url": "ftp://example.com/file", "mode": "auto"})
    assert resp.status_code == 400
    assert "prohibited scheme" in resp.json()["detail"].lower()

    # Empty URL
    resp = client.post("/api/v1/jobs", json={"url": "", "mode": "auto"})
    assert resp.status_code == 400 or resp.status_code == 422


def test_blocked_destination_ssrf():
    # Cloud metadata IP
    resp = client.post("/api/v1/jobs", json={"url": "http://169.254.169.254/latest/meta-data", "mode": "auto"})
    assert resp.status_code == 400
    assert "disallowed" in resp.json()["detail"].lower() or "blocked" in resp.json()["detail"].lower()

    # Internal private address
    resp = client.post("/api/v1/jobs", json={"url": "http://10.250.0.1/status", "mode": "auto"})
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_remote_http_403_handling(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/error-403"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        with SessionLocal() as db:
            job = job_service.create_job(db=db, url=url, mode="static")
            job_id = job.id

        await job_service.execute_job(job_id, url, "static")

        with SessionLocal() as db:
            completed_job = db.query(Job).filter(Job.id == job_id).first()
            assert completed_job.status == "completed"
            assert completed_job.http_status == 403


@pytest.mark.asyncio
async def test_remote_http_500_handling(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/error-500"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        with SessionLocal() as db:
            job = job_service.create_job(db=db, url=url, mode="static")
            job_id = job.id

        await job_service.execute_job(job_id, url, "static")

        with SessionLocal() as db:
            completed_job = db.query(Job).filter(Job.id == job_id).first()
            assert completed_job.status == "completed"
            assert completed_job.http_status == 500


def test_expired_result_returns_410_gone():
    from datetime import timedelta
    job_res = get_mock_scraping_result()
    with SessionLocal() as db:
        expired_job = Job(
            id="expired-result-job",
            url=job_res.page_info.requested_url,
            mode="static",
            status="completed",
            result_data=job_res.model_dump_json(),
            expires_at=utc_now() - timedelta(hours=2),
        )
        db.merge(expired_job)
        db.commit()

    # Accessing result should return 410 Gone
    resp = client.get("/api/v1/jobs/expired-result-job/result")
    assert resp.status_code == 410
    assert "expired" in resp.json()["detail"].lower()

    # Downloading should also return 410 Gone
    resp_dl = client.get("/api/v1/jobs/expired-result-job/download/json")
    assert resp_dl.status_code == 410
    assert "expired" in resp_dl.json()["detail"].lower()


def test_backend_health_routes():
    # Health check is available on /health, /api/health, and /api/v1/health
    resp1 = client.get("/health")
    assert resp1.status_code == 200
    assert resp1.json()["status"] == "healthy"

    resp2 = client.get("/api/health")
    assert resp2.status_code == 200
    assert resp2.json()["status"] == "healthy"

    resp3 = client.get(f"{settings.API_V1_PREFIX}/health")
    assert resp3.status_code == 200
    assert resp3.json()["status"] == "healthy"


def test_sse_reconnection_live_sync():
    with SessionLocal() as db:
        job = Job(
            id="sse-reconnect-sync-job",
            url="https://example.com/sync",
            mode="static",
            status="running",
            expires_at=utc_now() + timedelta(hours=24),
        )
        db.merge(job)
        db.commit()

    # When client reconnects to an in-progress running job, it should immediately receive current status
    with client.stream("GET", "/api/v1/jobs/sse-reconnect-sync-job/events") as response:
        assert response.status_code == 200
        line = response.iter_lines()
        first_line = next(line)
        assert "event: progress" in first_line or "data:" in first_line


def test_job_not_found_404():
    resp = client.get("/api/v1/jobs/non-existent-uuid-999")
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


def test_rate_limit_rejection_429():
    IPRateLimiter.reset()
    orig = settings.RATE_LIMIT_EXPORT_PER_MINUTE
    settings.RATE_LIMIT_EXPORT_PER_MINUTE = 2
    try:
        # Create completed job for export testing
        job_res = get_mock_scraping_result()
        with SessionLocal() as db:
            job = Job(
                id="rate-test-job",
                url=job_res.page_info.requested_url,
                mode="static",
                status="completed",
                result_data=job_res.model_dump_json(),
                expires_at=utc_now() + timedelta(hours=24),
            )
            db.merge(job)
            db.commit()

        # Two downloads succeed
        client.get("/api/v1/jobs/rate-test-job/download/json")
        client.get("/api/v1/jobs/rate-test-job/download/json")

        # Third download hits 429
        resp = client.get("/api/v1/jobs/rate-test-job/download/json")
        assert resp.status_code == 429
        assert "Retry-After" in resp.headers
    finally:
        settings.RATE_LIMIT_EXPORT_PER_MINUTE = orig
        IPRateLimiter.reset()


@pytest.mark.asyncio
async def test_rendering_timeout_handling():
    with SessionLocal() as db:
        job = job_service.create_job(db=db, url="https://example.com/timeout", mode="playwright")
        job_id = job.id

    with patch("app.engine.router.ScrapingEngineRouter.fetch", side_effect=TimeoutError("Browser timed out")):
        with patch("app.security.robots.robots_checker.check_url_allowed", new_callable=AsyncMock) as mock_robots:
            mock_robots.return_value = (True, "allowed", "")
            await job_service.execute_job(job_id, "https://example.com/timeout", "playwright")

    with SessionLocal() as db:
        failed_job = db.query(Job).filter(Job.id == job_id).first()
        assert failed_job.status == "failed"
        assert failed_job.error_code == "TIMEOUT"


@pytest.mark.asyncio
async def test_interrupted_job_recovery():
    import uuid

    unique_id = f"stuck-job-{uuid.uuid4()}"
    with SessionLocal() as db:
        job = Job(
            id=unique_id,
            url="https://example.com/stuck",
            mode="auto",
            status="validating",
            completed_at=None,
            expires_at=utc_now() + timedelta(hours=24),
        )
        db.add(job)
        db.commit()

        count = job_service.recover_interrupted_jobs(db)
        assert count >= 1

    with SessionLocal() as check_db:
        recovered = check_db.query(Job).filter(Job.id == unique_id).first()
        assert recovered.status == "failed"
        assert recovered.error_code == "INTERRUPTED_BY_RESTART"


def test_download_incomplete_job_rejected():
    with SessionLocal() as db:
        job = Job(
            id="pending-incomplete-job",
            url="https://example.com/pending",
            mode="static",
            status="pending",
            expires_at=utc_now() + timedelta(hours=24),
        )
        db.merge(job)
        db.commit()

    resp = client.get("/api/v1/jobs/pending-incomplete-job/download/json")
    assert resp.status_code == 400
    assert "not completed" in resp.json()["detail"].lower()


def test_sse_completed_job_immediate_event():
    job_res = get_mock_scraping_result()
    with SessionLocal() as db:
        job = Job(
            id="sse-immediate-test",
            url=job_res.page_info.requested_url,
            mode="static",
            status="completed",
            duration_ms=450,
            result_data=job_res.model_dump_json(),
            expires_at=utc_now() + timedelta(hours=24),
        )
        db.merge(job)
        db.commit()

    # Request SSE stream for already-completed job
    with client.stream("GET", "/api/v1/jobs/sse-immediate-test/events") as response:
        assert response.status_code == 200
        line = response.iter_lines()
        first_line = next(line)
        assert "event: completed" in first_line or "data:" in first_line

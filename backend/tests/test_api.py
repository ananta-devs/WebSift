from datetime import timedelta

from fastapi.testclient import TestClient

from app.db.models import Job, utc_now
from app.db.session import SessionLocal
from app.main import app
from tests.test_exporters import get_mock_scraping_result

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_create_job_ssrf_blocked():
    # Attempting to scrape loopback or private addresses must fail immediately
    response = client.post("/api/v1/jobs", json={"url": "http://127.0.0.1:8000", "mode": "auto"})
    assert response.status_code == 400
    assert "prohibited" in response.json()["detail"].lower() or "blocked" in response.json()["detail"].lower()

    # Prohibited scheme
    response = client.post("/api/v1/jobs", json={"url": "file:///etc/passwd", "mode": "auto"})
    assert response.status_code == 400


def test_create_job_success():
    response = client.post("/api/v1/jobs", json={"url": "https://example.com/test", "mode": "static"})
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["url"] == "https://example.com/test"
    assert data["status"] in ("pending", "running")


def test_list_and_get_job():
    # Create test record directly in DB
    job_res = get_mock_scraping_result()
    with SessionLocal() as db:
        job = Job(
            id=job_res.job_id,
            url=job_res.page_info.requested_url,
            mode="static",
            status="completed",
            http_status=200,
            duration_ms=1230,
            result_data=job_res.model_dump_json(),
            created_at=utc_now(),
            expires_at=utc_now() + timedelta(hours=24),
        )
        db.merge(job)
        db.commit()

    # List jobs
    list_resp = client.get("/api/v1/jobs")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1

    # Get single job
    get_resp = client.get(f"/api/v1/jobs/{job_res.job_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == job_res.job_id

    # Get result
    res_resp = client.get(f"/api/v1/jobs/{job_res.job_id}/result")
    assert res_resp.status_code == 200
    assert res_resp.json()["page_info"]["title"] == "Export Test Title"

    # Test downloads
    formats = ["json", "csv", "xlsx", "pdf", "txt", "markdown", "html", "zip"]
    for fmt in formats:
        dl_resp = client.get(f"/api/v1/jobs/{job_res.job_id}/download/{fmt}")
        assert dl_resp.status_code == 200
        assert len(dl_resp.content) > 50

    # Delete job
    del_resp = client.delete(f"/api/v1/jobs/{job_res.job_id}")
    assert del_resp.status_code == 200

    # Confirm 404 after deletion
    after_del = client.get(f"/api/v1/jobs/{job_res.job_id}")
    assert after_del.status_code == 404

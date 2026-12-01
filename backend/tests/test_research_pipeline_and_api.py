import json

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db.models import ResearchJob
from app.db.session import SessionLocal
from app.engine.base import RawFetchResult
from app.engine.router import scraping_router
from app.main import app
from app.research.pipeline import research_pipeline
from app.research.schemas import SearchCandidateSchema
from app.research.service import research_service
from app.security.robots import robots_checker


@pytest.fixture
def client():
    return TestClient(app)


@pytest.mark.asyncio
async def test_research_pipeline_bounded_scraping_and_robots(monkeypatch):
    """
    Verifies that the multi-source scraper honors RFC 9309 robots rules,
    properly tags blocked sources, and successfully scrapes eligible pages.
    """
    candidates = [
        SearchCandidateSchema(
            title="Allowed Source 1",
            url="https://allowed.org/article",
            normalized_url="https://allowed.org/article",
            domain="allowed.org",
            snippet="Allowed page snippet",
            provider="searxng",
            original_rank=1,
            is_selected=True,
        ),
        SearchCandidateSchema(
            title="Disallowed Source 2",
            url="https://disallowed.org/private",
            normalized_url="https://disallowed.org/private",
            domain="disallowed.org",
            snippet="Disallowed page snippet",
            provider="searxng",
            original_rank=2,
            is_selected=True,
        ),
    ]

    # Mock robots checker
    async def mock_robots(url: str):
        if "disallowed.org" in url:
            return False, "disallowed", "Disallowed by User-Agent rule"
        return True, "allowed", "Allowed"

    monkeypatch.setattr(robots_checker, "check_url_allowed", mock_robots)

    # Mock scraping router fetch
    async def mock_fetch(target_url: str, mode: str = "auto"):
        return RawFetchResult(
            requested_url=target_url,
            final_url=target_url,
            status_code=200,
            headers={"content-type": "text/html"},
            html_content="""
            <html>
              <head><title>Test Article</title></head>
              <body>
                <h1>Research Title</h1>
                <p>This is a meaningful extracted paragraph discussing renewable solar energy advances.</p>
              </body>
            </html>
            """,
            engine_used="static",
            duration_seconds=0.1,
            content_type="text/html",
        )

    monkeypatch.setattr(scraping_router, "fetch", mock_fetch)

    sources = await research_pipeline.scrape_sources(
        job_id="test-job-123",
        candidates=candidates,
        mode="auto",
    )

    assert len(sources) == 2
    # S1 should be scraped
    assert sources[0].source_identifier == "S1"
    assert sources[0].scraping_status == "scraped"
    assert sources[0].extracted_data is not None

    # S2 should be blocked by robots.txt
    assert sources[1].source_identifier == "S2"
    assert sources[1].scraping_status == "robots_disallowed"
    assert "Disallowed by User-Agent rule" in (sources[1].extraction_error or "")


@pytest.mark.asyncio
async def test_full_research_service_execution(monkeypatch):
    """
    Simulates end-to-end execution of a research job via ResearchService using MockSearchProvider.
    """
    monkeypatch.setattr(settings, "SEARCH_PROVIDER", "mock")

    # Mock scraping router fetch
    async def mock_fetch(target_url: str, mode: str = "auto"):
        return RawFetchResult(
            requested_url=target_url,
            final_url=target_url,
            status_code=200,
            headers={"content-type": "text/html"},
            html_content="""
            <html>
              <head><title>Quantum Computing Advances</title></head>
              <body>
                <h1>Quantum Breakthroughs</h1>
                <p>Quantum computing utilizes qubits and superposition to solve complex optimization problems exponentially faster.</p>
                <p>Error mitigation and fault-tolerant logical qubits remain primary engineering hurdles.</p>
              </body>
            </html>
            """,
            engine_used="static",
            duration_seconds=0.05,
            content_type="text/html",
        )

    monkeypatch.setattr(scraping_router, "fetch", mock_fetch)

    with SessionLocal() as db:
        job = research_service.create_job(
            db=db,
            query="Quantum Computing Advances",
            category="science",
            source_limit=3,
        )
        job_id = job.id

    await research_service.execute_job(
        job_id=job_id,
        query="Quantum Computing Advances",
        category="science",
        time_range=None,
        safesearch=1,
        source_limit=3,
        mode="auto",
    )

    with SessionLocal() as db:
        finished_job = db.query(ResearchJob).filter(ResearchJob.id == job_id).first()
        assert finished_job is not None
        assert finished_job.status in ("completed", "completed_with_warnings")
        assert finished_job.sources_scraped > 0
        assert finished_job.result_data is not None

        result_dict = json.loads(finished_job.result_data)
        assert result_dict["query"] == "Quantum Computing Advances"
        assert len(result_dict["findings"]) > 0
        assert len(result_dict["sources"]) > 0
        assert len(result_dict["references"]) > 0
        assert result_dict["findings"][0]["citation_identifier"] == "S1"


def test_research_api_endpoints(client, monkeypatch):
    monkeypatch.setattr(settings, "SEARCH_PROVIDER", "mock")

    # 1. Create Research Job
    payload = {
        "query": "Artificial Intelligence in Medicine",
        "category": "science",
        "language": "en",
        "source_limit": 4,
        "mode": "auto",
    }
    resp = client.post("/api/v1/research/jobs", json=payload)
    assert resp.status_code == 201
    job_data = resp.json()
    job_id = job_data["id"]
    assert job_data["query"] == "Artificial Intelligence in Medicine"
    assert job_data["status"] == "pending"

    # 2. List Research Jobs
    list_resp = client.get("/api/v1/research/jobs")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert any(j["id"] == job_id for j in items)

    # 3. Get Research Job Status
    detail_resp = client.get(f"/api/v1/research/jobs/{job_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == job_id

    # 4. Delete Research Job
    del_resp = client.delete(f"/api/v1/research/jobs/{job_id}")
    assert del_resp.status_code == 200
    assert f"Research job {job_id} successfully deleted" in del_resp.json()["message"]

    # 5. Verify 404 after deletion
    del_check = client.get(f"/api/v1/research/jobs/{job_id}")
    assert del_check.status_code == 404

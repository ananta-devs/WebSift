from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.db.models import Job
from app.db.session import SessionLocal
from app.engine.router import ScrapingEngineRouter
from app.engine.static import StaticEngine
from app.security.robots import RobotsChecker
from app.security.ssrf import SSRFSecurityError
from app.services.job_service import job_service


@pytest.mark.asyncio
async def test_static_engine_oversized_response():
    engine = StaticEngine()
    fake_body = b"A" * (11 * 1024 * 1024)  # 11 MB > 10 MB limit
    mock_resp = httpx.Response(
        200,
        content=fake_body,
        headers={"content-type": "text/html"},
        request=httpx.Request("GET", "https://example.com"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        with pytest.raises(SSRFSecurityError, match="configured limit"):
            await engine.fetch("https://example.com/oversized")


@pytest.mark.asyncio
async def test_static_engine_redirect_chain_safe():
    engine = StaticEngine()
    resp_redirect = httpx.Response(
        301,
        headers={"location": "https://example.com/final-destination"},
        request=httpx.Request("GET", "https://example.com/start"),
    )
    resp_final = httpx.Response(
        200,
        text="<html><body><h1>Final Destination</h1></body></html>",
        headers={"content-type": "text/html"},
        request=httpx.Request("GET", "https://example.com/final-destination"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = [resp_redirect, resp_final]
        result = await engine.fetch("https://example.com/start")
        assert result.final_url == "https://example.com/final-destination"
        assert result.status_code == 200
        assert len(result.redirect_chain) == 2


@pytest.mark.asyncio
async def test_static_engine_redirect_to_private_blocked():
    engine = StaticEngine()
    resp_redirect_evil = httpx.Response(
        302,
        headers={"location": "http://127.0.0.1:8000/internal-secret"},
        request=httpx.Request("GET", "https://example.com/start"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = resp_redirect_evil
        with pytest.raises(SSRFSecurityError):
            await engine.fetch("https://example.com/start")


def test_spa_heuristics():
    router = ScrapingEngineRouter()

    # Empty SPA mount point
    spa_html_1 = "<!DOCTYPE html><html><head><title>App</title></head><body><div id='root'></div><script src='/static/js/main.chunk.js'></script><script src='/static/js/bundle.js'></script></body></html>"
    is_spa, reason = router.is_likely_spa(spa_html_1)
    assert is_spa is True
    assert "mount point" in reason

    # Noscript tag warning
    spa_html_2 = "<!DOCTYPE html><html><head><title>App Requires JS</title></head><body><noscript>You need to enable JavaScript to run this app.</noscript></body></html>"
    is_spa, reason = router.is_likely_spa(spa_html_2)
    assert is_spa is True
    assert "JavaScript" in reason

    # Normal static webpage with sufficient readable text
    static_html = "<html><body><h1>Article</h1><p>" + ("Sample text paragraph content. " * 20) + "</p></body></html>"
    is_spa, _ = router.is_likely_spa(static_html)
    assert is_spa is False


@pytest.mark.asyncio
async def test_robots_checker_allowed_and_disallowed():
    checker = RobotsChecker(cache_ttl_seconds=60)

    robots_txt_content = """
User-agent: *
Disallow: /admin/
Disallow: /private/
Allow: /admin/public/
"""
    resp_200 = httpx.Response(
        200,
        text=robots_txt_content,
        request=httpx.Request("GET", "https://example.com/robots.txt"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = resp_200

        # /blog is allowed
        allowed, decision, _ = await checker.check_url_allowed("https://example.com/blog")
        assert allowed is True
        assert decision == "allowed"

        # /admin/secret is disallowed
        allowed, decision, _ = await checker.check_url_allowed("https://example.com/admin/secret")
        assert allowed is False
        assert decision == "disallowed"

        # /admin/public/page is allowed (Allow rule override)
        allowed, decision, _ = await checker.check_url_allowed("https://example.com/admin/public/page")
        assert allowed is True
        assert decision == "allowed"


@pytest.mark.asyncio
async def test_robots_checker_404_missing():
    checker = RobotsChecker(cache_ttl_seconds=60)
    resp_404 = httpx.Response(
        404,
        request=httpx.Request("GET", "https://example.com/robots.txt"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = resp_404
        allowed, decision, _ = await checker.check_url_allowed("https://example.com/any-page")
        assert allowed is True
        assert decision == "missing"


@pytest.mark.asyncio
async def test_job_service_execute_job_flow():
    with SessionLocal() as db:
        job = job_service.create_job(db=db, url="https://example.com/test-article", mode="static")
        job_id = job.id

    mock_html = """
    <html>
        <head><title>Mock WebSift Scraped Page</title></head>
        <body>
            <h1>Extracted Heading</h1>
            <p>Extracted body text paragraph for end to end test flow.</p>
        </body>
    </html>
    """
    mock_resp = httpx.Response(
        200,
        text=mock_html,
        headers={"content-type": "text/html"},
        request=httpx.Request("GET", "https://example.com/test-article"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        await job_service.execute_job(job_id, "https://example.com/test-article", "static")

    with SessionLocal() as db:
        updated_job = db.query(Job).filter(Job.id == job_id).first()
        assert updated_job.status == "completed"
        assert updated_job.http_status == 200
        assert updated_job.duration_ms is not None
        assert "Mock WebSift Scraped Page" in updated_job.result_data


@pytest.mark.asyncio
async def test_job_service_robots_disallowed_flow():
    with SessionLocal() as db:
        job = job_service.create_job(db=db, url="https://example.com/forbidden-path", mode="static")
        job_id = job.id

    with patch("app.security.robots.robots_checker.check_url_allowed", new_callable=AsyncMock) as mock_robots:
        mock_robots.return_value = (False, "disallowed", "Disallowed by User-agent: * rule")
        await job_service.execute_job(job_id, "https://example.com/forbidden-path", "static")

    with SessionLocal() as db:
        updated_job = db.query(Job).filter(Job.id == job_id).first()
        assert updated_job.status == "failed"
        assert updated_job.error_code == "ROBOTS_DISALLOWED"
        assert "Disallowed by User-agent: *" in updated_job.error_message

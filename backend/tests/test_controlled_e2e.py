from unittest.mock import patch

import pytest

from app.engine.browser import BrowserEngine
from app.engine.static import StaticEngine
from app.extractors.pipeline import ExtractionPipeline
from app.security.robots import RobotsChecker
from tests.fixtures.controlled_server import ControlledFixtureServer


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


# Allow loopback specifically for these controlled fixture server tests
def allow_loopback_for_fixtures(ip):
    # Only allow 127.0.0.1 for the fixture test
    if str(ip) == "127.0.0.1":
        return False, ""
    from app.security.ssrf import BLOCKED_IPV4_NETWORKS
    for net in BLOCKED_IPV4_NETWORKS:
        if ip in net:
            return True, f"Blocked {net}"
    return False, ""


@pytest.mark.asyncio
async def test_fixture_1_static_page(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/static-page"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        engine = StaticEngine()
        raw = await engine.fetch(url)
        assert raw.status_code == 200
        result = ExtractionPipeline.process("job-fix-1", raw)

        assert result.page_info.title == "Static Test Webpage"
        assert len(result.headings) == 2
        assert result.headings[0].text == "Main Static Heading"
        assert result.headings[1].text == "Subheading Example"
        assert len(result.text.paragraphs) == 2
        assert result.stats.word_count > 15


@pytest.mark.asyncio
async def test_fixture_2_spa_client_rendering(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/spa-page"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        engine = BrowserEngine()
        raw = await engine.fetch(url)
        assert raw.status_code == 200
        result = ExtractionPipeline.process("job-fix-2", raw)

        assert result.page_info.title == "SPA Hydration Target"
        # Confirm that client-side injected DOM content was captured
        assert "Client Rendered Heading" in [h.text for h in result.headings]
        assert any("Dynamic text injected" in p for p in result.text.paragraphs)


@pytest.mark.asyncio
async def test_fixture_3_links_and_images(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/media-links"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        engine = StaticEngine()
        raw = await engine.fetch(url)
        result = ExtractionPipeline.process("job-fix-3", raw)

        assert len(result.links) >= 2
        internal_link = next(lnk for lnk in result.links if "internal-doc" in lnk.href)
        assert internal_link.is_internal is True
        assert "nofollow" in internal_link.rel

        external_link = next(lnk for lnk in result.links if "external-service.org" in lnk.href)
        assert external_link.is_internal is False
        assert external_link.target == "_blank"

        assert len(result.images) == 1
        img = result.images[0]
        assert img.alt == "Sample Photography"
        assert img.width == 800
        assert img.height == 600
        assert len(img.srcset) == 2


@pytest.mark.asyncio
async def test_fixture_4_multiple_tables(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/multi-tables"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        engine = StaticEngine()
        raw = await engine.fetch(url)
        result = ExtractionPipeline.process("job-fix-4", raw)

        assert len(result.tables) == 2
        t1, t2 = result.tables[0], result.tables[1]
        assert t1.caption == "Performance Metrics"
        assert t1.headers == ["Service", "Latency", "Throughput"]
        assert len(t1.rows) == 2

        assert t2.caption == "Financial Summary"
        assert t2.headers == ["Quarter", "Revenue"]
        assert len(t2.rows) == 2


@pytest.mark.asyncio
async def test_fixture_5_json_ld(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/json-ld-page"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        engine = StaticEngine()
        raw = await engine.fetch(url)
        result = ExtractionPipeline.process("job-fix-5", raw)

        assert len(result.structured_data) == 1
        schema = result.structured_data[0]
        assert schema["@type"] == "Article"
        assert schema["headline"] == "Structured Data Verification in WebSift"
        assert schema["author"]["name"] == "Lead Test Architect"


@pytest.mark.asyncio
async def test_fixture_6_malformed_html(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/malformed-html"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        engine = StaticEngine()
        raw = await engine.fetch(url)
        result = ExtractionPipeline.process("job-fix-6", raw)

        assert result.page_info.title == "Malformed Tags"
        assert len(result.headings) == 1
        assert result.headings[0].text == "Broken Heading"
        assert len(result.tables) == 1


@pytest.mark.asyncio
async def test_fixture_7_http_500_error(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/error-500"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        engine = StaticEngine()
        raw = await engine.fetch(url)
        assert raw.status_code == 500


@pytest.mark.asyncio
async def test_fixture_8_robots_restriction(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/robots-restricted/secret"
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        checker = RobotsChecker()
        allowed, decision, msg = await checker.check_url_allowed(url)
        assert allowed is False
        assert decision == "disallowed"
        assert "disallowed by robots.txt" in msg

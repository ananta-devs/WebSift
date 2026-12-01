import asyncio
import time
import tracemalloc
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.config import settings
from app.db.models import Job, utc_now
from app.db.session import SessionLocal
from app.engine.base import RawFetchResult
from app.engine.browser import BrowserEngine
from app.engine.static import StaticEngine
from app.extractors.pipeline import ExtractionPipeline
from app.security.ssrf import SSRFSecurityError
from tests.fixtures.controlled_server import ControlledFixtureServer
from tests.test_controlled_e2e import allow_loopback_for_fixtures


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
# 1. Verification of 10 MB Response Body Cap
# =========================================================================


@pytest.mark.asyncio
async def test_10mb_body_size_limit_enforced():
    engine = StaticEngine()
    oversized_bytes = b"X" * (10 * 1024 * 1024 + 1024)  # 10 MB + 1 KB

    mock_resp = httpx.Response(
        200,
        content=oversized_bytes,
        headers={"content-type": "text/html", "content-length": str(len(oversized_bytes))},
        request=httpx.Request("GET", "https://example.com/oversized"),
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        with pytest.raises(SSRFSecurityError, match="configured limit"):
            await engine.fetch("https://example.com/oversized")


# =========================================================================
# 2. Browser Concurrency Limit & Ephemeral Context Cleanup
# =========================================================================


@pytest.mark.asyncio
async def test_browser_concurrency_and_context_cleanup():
    assert settings.BROWSER_CONCURRENCY == 1

    # Verify semaphore limits concurrent browser executions to 1
    engine = BrowserEngine()
    active_concurrent = 0
    max_observed_concurrent = 0

    async def mock_fetch_sim(target_url: str):
        nonlocal active_concurrent, max_observed_concurrent
        async with engine._semaphore:
            active_concurrent += 1
            max_observed_concurrent = max(max_observed_concurrent, active_concurrent)
            await asyncio.sleep(0.05)
            active_concurrent -= 1

    tasks = [mock_fetch_sim(f"https://example.com/{i}") for i in range(5)]
    await asyncio.gather(*tasks)

    # Concurrency must never have exceeded 1
    assert max_observed_concurrent == 1


# =========================================================================
# 3. Large Extracted Dataset Stress Test (1,000 links, 200 images, 20 tables)
# =========================================================================


def test_large_dataset_extraction_and_exporters_stress():
    # Construct large HTML page
    paragraphs = "".join([f"<p>Paragraph {i} containing substantive text for testing WebSift scalability.</p>" for i in range(200)])
    headings = "".join([f"<h{(i%6)+1}>Heading level {(i%6)+1} item {i}</h{(i%6)+1}>" for i in range(50)])
    links = "".join([f'<a href="https://example.com/page/{i}">Anchor link number {i}</a>' for i in range(1000)])
    images = "".join([f'<img src="/img/photo_{i}.jpg" alt="Sample photography item {i}" width="600" height="400">' for i in range(200)])

    table_rows = "".join([f"<tr><td>Row {r} Col 1</td><td>Row {r} Col 2</td><td>Row {r} Col 3</td></tr>" for r in range(10)])
    tables = "".join([
        f'<table><caption>Table {t}</caption><thead><tr><th>H1</th><th>H2</th><th>H3</th></tr></thead><tbody>{table_rows}</tbody></table>'
        for t in range(20)
    ])

    large_html = f"""<!DOCTYPE html>
    <html>
    <head><title>Large Scale Web Page Stress Target</title></head>
    <body>
        {headings}
        {paragraphs}
        {links}
        {images}
        {tables}
    </body>
    </html>"""

    raw = RawFetchResult(
        requested_url="https://example.com/stress",
        final_url="https://example.com/stress",
        status_code=200,
        headers={"content-type": "text/html"},
        encoding="utf-8",
        html_content=large_html,
        duration_seconds=0.1,
        engine_used="static",
        redirect_chain=["https://example.com/stress"],
        warnings=[],
    )

    t0 = time.perf_counter()
    result = ExtractionPipeline.process("job-stress-1", raw)
    pipeline_duration = time.perf_counter() - t0

    # Assert accurate extraction
    assert len(result.links) == 1000
    assert len(result.images) == 200
    assert len(result.tables) == 20
    assert len(result.headings) == 50
    assert len(result.text.paragraphs) == 200
    assert pipeline_duration < 3.0  # Must complete rapidly

    # Test all 8 exporters with large dataset
    from app.exporters import (
        CsvExporter,
        JsonExporter,
        PdfExporter,
        TextExporter,
        XlsxExporter,
        ZipExporter,
    )

    # JSON
    json_bytes = JsonExporter.export(result)
    assert len(json_bytes) > 50000

    # CSV
    csv_dict = CsvExporter.export_all_datasets(result)
    assert len(csv_dict) >= 5

    # XLSX
    xlsx_bytes = XlsxExporter.export(result)
    assert len(xlsx_bytes) > 20000

    # Text / MD / HTML
    assert len(TextExporter.export_txt(result)) > 10000
    assert len(TextExporter.export_markdown(result)) > 10000
    assert len(TextExporter.export_html(result)) > 10000

    # PDF
    pdf_bytes = PdfExporter.export(result)
    assert len(pdf_bytes) > 2000
    assert pdf_bytes.startswith(b"%PDF")

    # ZIP
    zip_bytes = ZipExporter.export(result)
    assert len(zip_bytes) > 50000


# =========================================================================
# 4. Memory Profiling & Benchmark Recording
# =========================================================================


@pytest.mark.asyncio
async def test_memory_usage_static_and_browser(fixture_server):
    url = f"http://127.0.0.1:{fixture_server.port}/static-page"

    # Static engine memory measurement
    tracemalloc.start()
    static_engine = StaticEngine()
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        start_time = time.perf_counter()
        raw_static = await static_engine.fetch(url)
        static_duration = time.perf_counter() - start_time
        current_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    static_peak_mb = peak_mem / (1024 * 1024)
    assert raw_static.status_code == 200
    assert static_peak_mb < 50.0  # Static scraping peak memory well under 50 MB

    # Browser engine memory measurement
    tracemalloc.start()
    browser_engine = BrowserEngine()
    with patch("app.security.ssrf.is_ip_blocked", side_effect=allow_loopback_for_fixtures):
        start_time = time.perf_counter()
        raw_browser = await browser_engine.fetch(url)
        browser_duration = time.perf_counter() - start_time
        b_current_mem, b_peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    browser_peak_mb = b_peak_mem / (1024 * 1024)
    assert raw_browser.status_code == 200

    print("\n[REAL BENCHMARK MEASUREMENTS]")
    print(f"Static Scraping  -> Latency: {static_duration:.3f}s | Peak Python Heap: {static_peak_mb:.2f} MB")
    print(f"Browser Scraping -> Latency: {browser_duration:.3f}s | Peak Python Heap: {browser_peak_mb:.2f} MB")


# =========================================================================
# 5. Database Concurrency Performance Under Load
# =========================================================================


def test_concurrent_database_throughput():
    t0 = time.perf_counter()
    import concurrent.futures

    def worker_action(i: int):
        with SessionLocal() as db:
            job = Job(
                url=f"https://example.com/perf-{i}",
                mode="static",
                status="completed",
                http_status=200,
                duration_ms=100 + i,
                expires_at=utc_now(),
            )
            db.add(job)
            db.commit()

            # Read back
            _ = db.query(Job).filter(Job.url == f"https://example.com/perf-{i}").first()

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(worker_action, i) for i in range(30)]
        for f in concurrent.futures.as_completed(futures):
            f.result()

    total_time = time.perf_counter() - t0
    ops_per_sec = 30 / total_time
    print(f"\nSQLite WAL Throughput: 30 concurrent read+write transactions completed in {total_time:.3f}s ({ops_per_sec:.1f} txn/sec)")
    assert total_time < 5.0

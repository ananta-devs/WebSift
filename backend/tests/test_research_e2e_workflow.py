import io
import json
import zipfile

import openpyxl
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.engine.base import RawFetchResult
from app.engine.router import scraping_router
from app.main import app
from app.research.service import research_service

client = TestClient(app)


@pytest.mark.asyncio
async def test_complete_topic_research_e2e_workflow(monkeypatch):
    """
    Validates the end-to-end Topic Research workflow:
    1. Health check
    2. Submit topic research job
    3. Monitor job execution through completion
    4. Retrieve full research payload
    5. Verify extractive findings and citations [S1]
    6. Verify sources list and status attribution
    7. Verify single source detail retrieval
    8. Download all export formats (JSON, CSV, XLSX, PDF, TXT, MD, HTML, ZIP)
    9. Delete job and verify cascade cleanup
    """
    monkeypatch.setattr(settings, "SEARCH_PROVIDER", "mock")

    # Step 1: Health check
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "healthy"

    # Mock fetch so scraping router returns realistic content
    async def mock_fetch(target_url: str, mode: str = "auto"):
        return RawFetchResult(
            requested_url=target_url,
            final_url=target_url,
            status_code=200,
            headers={"content-type": "text/html"},
            html_content="""
            <html>
              <head><title>Energy Efficient Computing</title></head>
              <body>
                <h1>Green Data Center Systems</h1>
                <p>Green computing in data centers reduces electrical power consumption and carbon footprints through modern cooling architectures.</p>
                <p>Renewable power contracts and thermal telemetry allow hyperscale operators to achieve near unity power usage effectiveness.</p>
              </body>
            </html>
            """,
            engine_used="static",
            duration_seconds=0.08,
            content_type="text/html",
        )

    monkeypatch.setattr(scraping_router, "fetch", mock_fetch)

    # Step 2: Submit research job
    post_payload = {
        "query": "Green Computing in Data Centers",
        "category": "science",
        "language": "en",
        "source_limit": 4,
        "mode": "auto",
    }
    create_resp = client.post("/api/v1/research/jobs", json=post_payload)
    assert create_resp.status_code == 201
    job_data = create_resp.json()
    job_id = job_data["id"]
    assert job_data["query"] == "Green Computing in Data Centers"
    assert job_data["status"] == "pending"

    # Step 3: Execute job
    await research_service.execute_job(
        job_id=job_id,
        query="Green Computing in Data Centers",
        category="science",
        time_range=None,
        safesearch=1,
        source_limit=4,
        mode="auto",
    )

    # Step 4: Verify status is completed
    status_resp = client.get(f"/api/v1/research/jobs/{job_id}")
    assert status_resp.status_code == 200
    job_detail = status_resp.json()
    assert job_detail["status"] in ("completed", "completed_with_warnings")
    assert job_detail["sources_scraped"] > 0

    # Step 5: Retrieve full research result
    result_resp = client.get(f"/api/v1/research/jobs/{job_id}/result")
    assert result_resp.status_code == 200
    result = result_resp.json()
    assert result["query"] == "Green Computing in Data Centers"
    assert len(result["findings"]) > 0
    assert len(result["sources"]) > 0
    assert len(result["references"]) > 0

    # Step 6: Verify findings and citation provenance
    first_finding = result["findings"][0]
    citation_id = first_finding["citation_identifier"]
    assert citation_id == "S1"
    assert "green computing" in first_finding["text"].lower() or "power" in first_finding["text"].lower()
    assert first_finding["source_url"].startswith("https://")

    # Step 7: Retrieve sources list and single source detail
    sources_resp = client.get(f"/api/v1/research/jobs/{job_id}/sources")
    assert sources_resp.status_code == 200
    sources = sources_resp.json()
    assert len(sources) > 0
    assert sources[0]["source_identifier"] == "S1"
    assert sources[0]["scraping_status"] == "scraped"

    single_source_resp = client.get(f"/api/v1/research/jobs/{job_id}/sources/S1")
    assert single_source_resp.status_code == 200
    single_source = single_source_resp.json()
    assert single_source["source_identifier"] == "S1"
    assert single_source["extracted_data"] is not None

    # Step 8: Download exports
    # JSON
    json_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/json")
    assert json_dl.status_code == 200
    assert json_dl.headers["content-type"] == "application/json"
    parsed_json = json.loads(json_dl.content)
    assert parsed_json["job_id"] == job_id

    # CSV
    csv_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/csv")
    assert csv_dl.status_code == 200
    assert csv_dl.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(csv_dl.content)) as zf:
        assert "findings.csv" in zf.namelist()
        assert "sources.csv" in zf.namelist()
        assert "source_metadata.csv" in zf.namelist()
        assert "search_candidates.csv" in zf.namelist()

    # XLSX
    xlsx_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/xlsx")
    assert xlsx_dl.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_dl.content))
    assert "Research Overview" in wb.sheetnames or "Overview" in wb.sheetnames
    assert "Evidence" in wb.sheetnames or "Findings" in wb.sheetnames
    assert "Sources" in wb.sheetnames
    assert "Search Results" in wb.sheetnames
    assert "Extracted Data" in wb.sheetnames

    # PDF
    pdf_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/pdf")
    assert pdf_dl.status_code == 200
    assert pdf_dl.headers["content-type"] == "application/pdf"
    assert pdf_dl.content.startswith(b"%PDF")

    # TXT
    txt_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/txt")
    assert txt_dl.status_code == 200
    assert "WEBSIFT TOPIC RESEARCH REPORT" in txt_dl.text

    # Markdown
    md_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/markdown")
    assert md_dl.status_code == 200
    assert "# WebSift Research Report" in md_dl.text
    assert "[S1]" in md_dl.text

    # HTML
    html_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/html")
    assert html_dl.status_code == 200
    assert "WebSift Topic Research" in html_dl.text

    # ZIP Bundle
    zip_dl = client.get(f"/api/v1/research/jobs/{job_id}/download/zip")
    assert zip_dl.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_dl.content)) as zf:
        assert "research_result.json" in zf.namelist()
        assert "report.md" in zf.namelist()
        assert "research_report.pdf" in zf.namelist()

    # Step 9: Delete job and verify cascade cleanup
    del_resp = client.delete(f"/api/v1/research/jobs/{job_id}")
    assert del_resp.status_code == 200

    # Ensure 404
    check_resp = client.get(f"/api/v1/research/jobs/{job_id}")
    assert check_resp.status_code == 404

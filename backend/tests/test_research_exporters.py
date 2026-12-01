import io
import json
import zipfile
from datetime import UTC, datetime

import openpyxl

from app.research.exporters import (
    ResearchCsvExporter,
    ResearchJsonExporter,
    ResearchPdfExporter,
    ResearchTextExporter,
    ResearchXlsxExporter,
    ResearchZipExporter,
)
from app.research.schemas import (
    FindingItem,
    ReferenceItem,
    ResearchOverview,
    ResearchResultSchema,
    ResearchSourceSchema,
    SearchCandidateSchema,
)


def _build_sample_result() -> ResearchResultSchema:
    now = datetime.now(UTC)
    overview = ResearchOverview(
        query="Green Computing Trends",
        normalized_query="green computing trends",
        provider="searxng",
        category="general",
        language="en",
        candidates_found=10,
        unique_candidates=8,
        sources_selected=3,
        sources_scraped=2,
        sources_restricted=1,
        sources_failed=0,
        evidence_count=3,
        created_at=now,
        completed_at=now,
        duration_ms=1200,
    )

    findings = [
        FindingItem(
            text="Data centers adopt liquid cooling to reduce Power Usage Effectiveness (PUE) below 1.15.",
            citation_identifier="S1",
            citations=["S1"],
            source_title="Energy Efficient Data Centers",
            source_url="https://greentech.org/data-centers",
            relevance_score=0.88,
            section_heading="Thermal Management",
        ),
        FindingItem(
            text="ARM-based server architectures offer up to 40% improvement in performance per watt.",
            citation_identifier="S2",
            citations=["S2"],
            source_title="Silicon Efficiency Benchmarks",
            source_url="https://siliconbench.io/arm-servers",
            relevance_score=0.75,
            section_heading="Processor Architecture",
        ),
    ]

    sources = [
        ResearchSourceSchema(
            id=1,
            source_identifier="S1",
            title="Energy Efficient Data Centers",
            original_url="https://greentech.org/data-centers",
            final_url="https://greentech.org/data-centers",
            domain="greentech.org",
            search_provider="searxng",
            original_rank=1,
            scraping_status="scraped",
            extraction_method="static",
            http_status=200,
            published_at="2026-01-20",
        ),
        ResearchSourceSchema(
            id=2,
            source_identifier="S2",
            title="Silicon Efficiency Benchmarks",
            original_url="https://siliconbench.io/arm-servers",
            final_url="https://siliconbench.io/arm-servers",
            domain="siliconbench.io",
            search_provider="searxng",
            original_rank=2,
            scraping_status="scraped",
            extraction_method="static",
            http_status=200,
            published_at="2026-02-05",
        ),
        ResearchSourceSchema(
            id=3,
            source_identifier="S3",
            title="Restricted Cloud Report",
            original_url="https://cloudenterprise.com/report",
            domain="cloudenterprise.com",
            search_provider="searxng",
            original_rank=3,
            scraping_status="robots_disallowed",
            extraction_error="Disallowed by robots.txt",
        ),
    ]

    candidates = [
        SearchCandidateSchema(
            title="Energy Efficient Data Centers",
            url="https://greentech.org/data-centers",
            normalized_url="https://greentech.org/data-centers",
            domain="greentech.org",
            snippet="Liquid cooling and renewable energy in data centers.",
            provider="searxng",
            original_rank=1,
            is_selected=True,
        ),
        SearchCandidateSchema(
            title="Silicon Efficiency Benchmarks",
            url="https://siliconbench.io/arm-servers",
            normalized_url="https://siliconbench.io/arm-servers",
            domain="siliconbench.io",
            snippet="Server processor energy consumption tests.",
            provider="searxng",
            original_rank=2,
            is_selected=True,
        ),
    ]

    references = [
        ReferenceItem(
            citation_identifier="S1",
            title="Energy Efficient Data Centers",
            url="https://greentech.org/data-centers",
            domain="greentech.org",
            scraping_status="scraped",
            provider_rank=1,
        ),
        ReferenceItem(
            citation_identifier="S2",
            title="Silicon Efficiency Benchmarks",
            url="https://siliconbench.io/arm-servers",
            domain="siliconbench.io",
            scraping_status="scraped",
            provider_rank=2,
        ),
    ]

    return ResearchResultSchema(
        job_id="test-job-green-1",
        query="Green Computing Trends",
        overview=overview,
        findings=findings,
        sources=sources,
        candidates=candidates,
        references=references,
    )


def test_json_exporter():
    res = _build_sample_result()
    out = ResearchJsonExporter.export(res)
    parsed = json.loads(out)
    assert parsed["query"] == "Green Computing Trends"
    assert len(parsed["findings"]) == 2
    assert parsed["findings"][0]["citation_identifier"] == "S1"


def test_csv_exporter_and_formula_injection():
    res = _build_sample_result()
    # Inject formula injection string in a title to ensure sanitization
    res.sources[0].title = "=cmd|' /C calc'!A0"

    datasets = ResearchCsvExporter.export_all_datasets(res)
    assert "findings.csv" in datasets
    assert "sources.csv" in datasets
    assert "search_candidates.csv" in datasets

    # Verify formula sanitization (leading quote prepended)
    sources_csv = datasets["sources.csv"]
    assert "'=cmd|' /C calc'!A0" in sources_csv or "\\'=cmd" in sources_csv or "'=cmd" in sources_csv


def test_xlsx_exporter():
    res = _build_sample_result()
    xlsx_bytes = ResearchXlsxExporter.export(res)
    assert len(xlsx_bytes) > 500

    wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes))
    assert "Research Overview" in wb.sheetnames or "Overview" in wb.sheetnames
    assert "Evidence" in wb.sheetnames or "Findings" in wb.sheetnames
    assert "Sources" in wb.sheetnames
    assert "Search Results" in wb.sheetnames
    assert "Extracted Data" in wb.sheetnames

    ev_sheet = wb["Evidence"] if "Evidence" in wb.sheetnames else wb["Findings"]
    assert ev_sheet.cell(row=2, column=1).value == "S1"


def test_pdf_exporter():
    res = _build_sample_result()
    pdf_bytes = ResearchPdfExporter.export(res)
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF")


def test_text_and_markdown_exporter():
    res = _build_sample_result()

    md = ResearchTextExporter.export_markdown(res)
    assert "# WebSift Research Report: Green Computing Trends" in md
    assert "[S1]" in md
    assert "| S1 |" in md

    txt = ResearchTextExporter.export_txt(res)
    assert "WEBSIFT TOPIC RESEARCH REPORT: GREEN COMPUTING TRENDS" in txt
    assert "[S1]" in txt

    html_out = ResearchTextExporter.export_html(res)
    assert "WebSift Topic Research" in html_out
    assert "Green Computing Trends" in html_out
    assert 'class="badge">S1</a>' in html_out


def test_zip_exporter():
    res = _build_sample_result()
    zip_bytes = ResearchZipExporter.export(res)
    assert len(zip_bytes) > 1000

    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        assert "research_result.json" in names
        assert "report.md" in names
        assert "report.txt" in names
        assert "report.html" in names
        assert "research_data.xlsx" in names
        assert "research_report.pdf" in names
        assert "csv/findings.csv" in names
        assert "csv/sources.csv" in names

import csv
import io
import json
import zipfile

import openpyxl

from app.exporters import (
    CsvExporter,
    JsonExporter,
    PdfExporter,
    TextExporter,
    XlsxExporter,
    ZipExporter,
)
from app.schemas.result import (
    ExtractionStats,
    HeadingItem,
    ImageItem,
    LinkItem,
    MetadataBundle,
    PageInfo,
    ScrapingResult,
    TableItem,
    TextExtraction,
)


def get_mock_scraping_result() -> ScrapingResult:
    return ScrapingResult(
        job_id="test-job-9999",
        page_info=PageInfo(
            requested_url="https://example.com/blog",
            final_url="https://example.com/blog/sample",
            domain="example.com",
            title="Export Test Title",
            meta_description="A mock description for export testing.",
            canonical_url="https://example.com/blog/sample",
            language="en",
            http_status=200,
            content_type="text/html",
            fetch_timestamp="2026-11-22T17:00:00Z",
            duration_seconds=1.23,
            extraction_method="static",
            robots_decision="allowed",
        ),
        text=TextExtraction(
            main_text="First readable paragraph.\nSecond detailed paragraph.",
            paragraphs=["First readable paragraph.", "Second detailed paragraph."],
            word_count=8,
            character_count=52,
        ),
        headings=[
            HeadingItem(index=1, level=1, text="Primary Title"),
            HeadingItem(index=2, level=2, text="Secondary Section"),
        ],
        links=[
            LinkItem(
                index=1,
                href="/internal",
                resolved_url="https://example.com/internal",
                text="Internal Link",
                is_internal=True,
                rel=["nofollow"],
                target="_blank",
            ),
            LinkItem(
                index=2,
                href="=cmd|' /C calc'!A0",  # Test formula injection payload
                resolved_url="https://external.org",
                text="=SUM(1,2)",          # Test formula injection in text
                is_internal=False,
                rel=[],
                target=None,
            ),
        ],
        images=[
            ImageItem(
                index=1,
                src="/img.png",
                resolved_url="https://example.com/img.png",
                alt="Alt Test Image",
                width=300,
                height=200,
                loading="lazy",
                srcset=["https://example.com/img-300.png"],
            )
        ],
        tables=[
            TableItem(
                index=1,
                caption="Data Table",
                headers=["Col A", "Col B"],
                rows=[["Value 1", "Value 2"], ["=SUM(A1:B1)", "Value 4"]],
                row_count=2,
                col_count=2,
            )
        ],
        metadata=MetadataBundle(
            standard={"author": "WebSift Engineer"},
            open_graph={"og:type": "article"},
            twitter_card={"twitter:card": "summary"},
            robots="index, follow",
        ),
        structured_data=[{"@context": "https://schema.org", "@type": "Article", "title": "Export Test"}],
        sanitized_html="<main><h1>Primary Title</h1><p>First readable paragraph.</p></main>",
        stats=ExtractionStats(
            text_length=52,
            word_count=8,
            heading_count=2,
            link_count=2,
            internal_link_count=1,
            external_link_count=1,
            image_count=1,
            table_count=1,
            structured_data_count=1,
        ),
    )


def test_json_exporter():
    res = get_mock_scraping_result()
    exported = JsonExporter.export(res)
    parsed = json.loads(exported)
    assert parsed["job_id"] == "test-job-9999"
    assert parsed["page_info"]["title"] == "Export Test Title"
    assert len(parsed["headings"]) == 2


def test_csv_exporter_and_formula_safety():
    res = get_mock_scraping_result()
    links_csv = CsvExporter.export_links(res)
    assert links_csv.startswith("\ufeff")  # Confirms UTF-8 BOM for Excel
    reader = list(csv.reader(io.StringIO(links_csv.lstrip("\ufeff"))))
    assert len(reader) >= 3
    # Check that formula payloads were escaped with leading single quote
    row_with_formula = next(r for r in reader if "external.org" in r[2])
    assert row_with_formula[1].startswith("'=")   # Anchor text was =SUM(1,2)
    assert row_with_formula[3].startswith("'=")   # Original href was =cmd|...

    tables_csv = CsvExporter.export_tables(res)
    assert "'=SUM(A1:B1)" in tables_csv

    all_csvs = CsvExporter.export_all_datasets(res)
    assert "paragraphs.csv" in all_csvs
    assert all_csvs["paragraphs.csv"].startswith("\ufeff")
    assert "First readable paragraph." in all_csvs["paragraphs.csv"]


def test_xlsx_exporter_and_sheets():
    res = get_mock_scraping_result()
    xlsx_bytes = XlsxExporter.export(res)
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes))

    expected_sheets = [
        "Overview", "Text", "Headings", "Links",
        "Images", "Tables", "Metadata", "Structured Data"
    ]
    for sheet_name in expected_sheets:
        assert sheet_name in wb.sheetnames

    # Check formula neutralization in Links sheet
    ws_links = wb["Links"]
    found_escaped = False
    for row in ws_links.iter_rows(values_only=True):
        if any(str(v).startswith("'=") for v in row if v):
            found_escaped = True
            break
    assert found_escaped is True


def test_pdf_exporter():
    res = get_mock_scraping_result()
    pdf_bytes = PdfExporter.export(res)
    assert len(pdf_bytes) > 500
    # Valid PDF magic header
    assert pdf_bytes.startswith(b"%PDF-")


def test_text_and_markdown_exporter():
    res = get_mock_scraping_result()
    txt = TextExporter.export_txt(res)
    assert "TITLE: Export Test Title" in txt
    assert "First readable paragraph." in txt

    md = TextExporter.export_markdown(res)
    assert "# Export Test Title" in md
    assert "- **H1:** Primary Title" in md
    assert "---" in md


def test_zip_exporter():
    res = get_mock_scraping_result()
    zip_bytes = ZipExporter.export(res)
    zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
    file_list = zf.namelist()

    assert "result.json" in file_list
    assert "data.xlsx" in file_list
    assert "report.pdf" in file_list
    assert "content.md" in file_list
    assert "content.txt" in file_list
    assert "reader.html" in file_list
    assert "csv/links.csv" in file_list
    assert "csv/tables.csv" in file_list

    # Ensure files in zip are non-empty
    assert len(zf.read("result.json")) > 100
    assert len(zf.read("report.pdf")) > 500

import io

import openpyxl
from openpyxl.styles import Font, PatternFill

from app.research.schemas import ResearchResultSchema
from app.security.sanitizer import sanitize_for_spreadsheet


class ResearchXlsxExporter:
    @staticmethod
    def export(result: ResearchResultSchema) -> bytes:
        wb = openpyxl.Workbook()

        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        title_font = Font(name="Calibri", size=14, bold=True, color="0F172A")

        # -------------------------------------------------------------
        # 1. Research Overview Sheet
        # -------------------------------------------------------------
        ws_overview = wb.active
        ws_overview.title = "Research Overview"
        ws_overview.views.sheetView[0].showGridLines = True

        ws_overview.cell(row=1, column=1, value="WebSift Topic Research Report").font = title_font
        ws_overview.cell(row=2, column=1, value=f"Topic: {result.query}").font = Font(size=12, italic=True)

        overview_data = [
            ("Research Query", result.overview.query),
            ("Search Provider", result.overview.provider),
            ("Category", result.overview.category),
            ("Language", result.overview.language),
            ("Candidates Discovered", result.overview.candidates_found),
            ("Unique Candidates", result.overview.unique_candidates),
            ("Selected Sources", result.overview.sources_selected),
            ("Successfully Scraped", result.overview.sources_scraped),
            ("Restricted Sources", result.overview.sources_restricted),
            ("Failed Sources", result.overview.sources_failed),
            ("Evidence Passages", result.overview.evidence_count),
            ("Created Timestamp", str(result.overview.created_at)),
            ("Duration (ms)", result.overview.duration_ms or 0),
        ]

        ws_overview.cell(row=4, column=1, value="Metric").font = header_font
        ws_overview.cell(row=4, column=1).fill = header_fill
        ws_overview.cell(row=4, column=2, value="Value").font = header_font
        ws_overview.cell(row=4, column=2).fill = header_fill

        for idx, (metric, val) in enumerate(overview_data, start=5):
            ws_overview.cell(row=idx, column=1, value=metric)
            ws_overview.cell(row=idx, column=2, value=str(val))

        ws_overview.column_dimensions["A"].width = 25
        ws_overview.column_dimensions["B"].width = 50

        # -------------------------------------------------------------
        # 2. Search Results Sheet
        # -------------------------------------------------------------
        ws_cands = wb.create_sheet(title="Search Results")
        ws_cands.views.sheetView[0].showGridLines = True

        cand_headers = ["Rank", "Title", "URL", "Domain", "Engine", "Published", "Selected", "Snippet"]
        for col_idx, h in enumerate(cand_headers, start=1):
            cell = ws_cands.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill

        for r_idx, c in enumerate(result.candidates, start=2):
            ws_cands.cell(row=r_idx, column=1, value=c.original_rank)
            ws_cands.cell(row=r_idx, column=2, value=sanitize_for_spreadsheet(c.title))
            ws_cands.cell(row=r_idx, column=3, value=sanitize_for_spreadsheet(c.url))
            ws_cands.cell(row=r_idx, column=4, value=c.domain)
            ws_cands.cell(row=r_idx, column=5, value=c.source_engine or c.provider)
            ws_cands.cell(row=r_idx, column=6, value=c.published_at or "")
            ws_cands.cell(row=r_idx, column=7, value="Yes" if c.is_selected else "No")
            ws_cands.cell(row=r_idx, column=8, value=sanitize_for_spreadsheet(c.snippet or ""))

        ws_cands.column_dimensions["A"].width = 8
        ws_cands.column_dimensions["B"].width = 35
        ws_cands.column_dimensions["C"].width = 45
        ws_cands.column_dimensions["D"].width = 20
        ws_cands.column_dimensions["E"].width = 15
        ws_cands.column_dimensions["F"].width = 15
        ws_cands.column_dimensions["G"].width = 10
        ws_cands.column_dimensions["H"].width = 50

        # -------------------------------------------------------------
        # 3. Sources Sheet
        # -------------------------------------------------------------
        ws_sources = wb.create_sheet(title="Sources")
        ws_sources.views.sheetView[0].showGridLines = True

        source_headers = ["Source ID", "Title", "Domain", "Status", "Method", "HTTP", "Robots", "Original URL", "Error"]
        for col_idx, h in enumerate(source_headers, start=1):
            cell = ws_sources.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill

        for r_idx, s in enumerate(result.sources, start=2):
            ws_sources.cell(row=r_idx, column=1, value=s.source_identifier)
            ws_sources.cell(row=r_idx, column=2, value=sanitize_for_spreadsheet(s.title))
            ws_sources.cell(row=r_idx, column=3, value=s.domain)
            ws_sources.cell(row=r_idx, column=4, value=s.scraping_status)
            ws_sources.cell(row=r_idx, column=5, value=s.extraction_method or "")
            ws_sources.cell(row=r_idx, column=6, value=s.http_status or "")
            ws_sources.cell(row=r_idx, column=7, value=s.robots_decision or "")
            ws_sources.cell(row=r_idx, column=8, value=sanitize_for_spreadsheet(s.original_url))
            ws_sources.cell(row=r_idx, column=9, value=sanitize_for_spreadsheet(s.extraction_error or ""))

        ws_sources.column_dimensions["A"].width = 12
        ws_sources.column_dimensions["B"].width = 35
        ws_sources.column_dimensions["C"].width = 20
        ws_sources.column_dimensions["D"].width = 15
        ws_sources.column_dimensions["E"].width = 12
        ws_sources.column_dimensions["F"].width = 10
        ws_sources.column_dimensions["G"].width = 12
        ws_sources.column_dimensions["H"].width = 45
        ws_sources.column_dimensions["I"].width = 30

        # -------------------------------------------------------------
        # 4. Evidence Sheet
        # -------------------------------------------------------------
        ws_evidence = wb.create_sheet(title="Evidence")
        ws_evidence.views.sheetView[0].showGridLines = True

        evidence_headers = ["Citation", "Source Title", "Source URL", "Score", "Section", "Evidence Excerpt"]
        for col_idx, h in enumerate(evidence_headers, start=1):
            cell = ws_evidence.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill

        for r_idx, f in enumerate(result.findings, start=2):
            ws_evidence.cell(row=r_idx, column=1, value=f.citation_identifier)
            ws_evidence.cell(row=r_idx, column=2, value=sanitize_for_spreadsheet(f.source_title))
            ws_evidence.cell(row=r_idx, column=3, value=sanitize_for_spreadsheet(f.source_url))
            ws_evidence.cell(row=r_idx, column=4, value=f.relevance_score)
            ws_evidence.cell(row=r_idx, column=5, value=sanitize_for_spreadsheet(f.section_heading or ""))
            ws_evidence.cell(row=r_idx, column=6, value=sanitize_for_spreadsheet(f.text))

        ws_evidence.column_dimensions["A"].width = 12
        ws_evidence.column_dimensions["B"].width = 30
        ws_evidence.column_dimensions["C"].width = 40
        ws_evidence.column_dimensions["D"].width = 10
        ws_evidence.column_dimensions["E"].width = 25
        ws_evidence.column_dimensions["F"].width = 60

        # -------------------------------------------------------------
        # 5. Extracted Data Sheet
        # -------------------------------------------------------------
        ws_extracted = wb.create_sheet(title="Extracted Data")
        ws_extracted.views.sheetView[0].showGridLines = True

        ext_headers = [
            "Source ID",
            "Domain",
            "Title",
            "Method",
            "Word Count",
            "Headings",
            "Links",
            "Images",
            "Tables",
            "Main Text Summary",
        ]
        for col_idx, h in enumerate(ext_headers, start=1):
            cell = ws_extracted.cell(row=1, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill

        row_counter = 2
        for s in result.sources:
            data = s.extracted_data or {}
            stats = data.get("stats", {})
            text_data = data.get("text", {})
            headings = data.get("headings", [])
            links = data.get("links", [])
            images = data.get("images", [])
            tables = data.get("tables", [])

            main_snippet = text_data.get("main_text", "")[:300].replace("\n", " ") if text_data.get("main_text") else ""

            ws_extracted.cell(row=row_counter, column=1, value=s.source_identifier)
            ws_extracted.cell(row=row_counter, column=2, value=s.domain)
            ws_extracted.cell(row=row_counter, column=3, value=sanitize_for_spreadsheet(s.title))
            ws_extracted.cell(row=row_counter, column=4, value=s.extraction_method or "")
            ws_extracted.cell(row=row_counter, column=5, value=stats.get("word_count", text_data.get("word_count", 0)))
            ws_extracted.cell(row=row_counter, column=6, value=len(headings))
            ws_extracted.cell(row=row_counter, column=7, value=len(links))
            ws_extracted.cell(row=row_counter, column=8, value=len(images))
            ws_extracted.cell(row=row_counter, column=9, value=len(tables))
            ws_extracted.cell(row=row_counter, column=10, value=sanitize_for_spreadsheet(main_snippet))
            row_counter += 1

        ws_extracted.column_dimensions["A"].width = 12
        ws_extracted.column_dimensions["B"].width = 25
        ws_extracted.column_dimensions["C"].width = 35
        ws_extracted.column_dimensions["D"].width = 12
        ws_extracted.column_dimensions["E"].width = 12
        ws_extracted.column_dimensions["F"].width = 10
        ws_extracted.column_dimensions["G"].width = 10
        ws_extracted.column_dimensions["H"].width = 10
        ws_extracted.column_dimensions["I"].width = 10
        ws_extracted.column_dimensions["J"].width = 60

        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

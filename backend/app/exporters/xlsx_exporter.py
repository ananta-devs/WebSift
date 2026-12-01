import io
import json

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.schemas.result import ScrapingResult
from app.security.sanitizer import sanitize_for_spreadsheet


class XlsxExporter:
    """Generates a professional multi-sheet Excel workbook with formula protection."""

    HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    HEADER_FILL = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    HEADER_ALIGN = Alignment(horizontal="left", vertical="center")

    @classmethod
    def _apply_header_style(cls, sheet, num_cols: int):
        for col in range(1, num_cols + 1):
            cell = sheet.cell(row=1, column=col)
            cell.font = cls.HEADER_FONT
            cell.fill = cls.HEADER_FILL
            cell.alignment = cls.HEADER_ALIGN

    @classmethod
    def _autofit_columns(cls, sheet, max_len: int = 50):
        for col in sheet.columns:
            col_letter = get_column_letter(col[0].column)
            max_col_len = 0
            for cell in col:
                val = str(cell.value or "")
                # Limit newline lines
                first_line = val.split("\n")[0]
                if len(first_line) > max_col_len:
                    max_col_len = len(first_line)
            sheet.column_dimensions[col_letter].width = min(max(max_col_len + 3, 12), max_len)

    @classmethod
    def export(cls, result: ScrapingResult) -> bytes:
        wb = openpyxl.Workbook()

        # 1. Overview Sheet
        ws_overview = wb.active
        ws_overview.title = "Overview"
        ws_overview.append(["Property", "Value"])
        cls._apply_header_style(ws_overview, 2)

        overview_rows = [
            ("Job ID", result.job_id),
            ("Page Title", sanitize_for_spreadsheet(result.page_info.title)),
            ("Requested URL", sanitize_for_spreadsheet(result.page_info.requested_url)),
            ("Final URL", sanitize_for_spreadsheet(result.page_info.final_url)),
            ("Domain", result.page_info.domain),
            ("HTTP Status", result.page_info.http_status),
            ("Extraction Method", result.page_info.extraction_method),
            ("Duration (seconds)", result.page_info.duration_seconds),
            ("Robots Decision", result.page_info.robots_decision),
            ("Language", result.page_info.language or "N/A"),
            ("Meta Description", sanitize_for_spreadsheet(result.page_info.meta_description or "N/A")),
            ("Canonical URL", sanitize_for_spreadsheet(result.page_info.canonical_url or "N/A")),
            ("Word Count", result.stats.word_count),
            ("Heading Count", result.stats.heading_count),
            ("Total Links", result.stats.link_count),
            ("Internal Links", result.stats.internal_link_count),
            ("External Links", result.stats.external_link_count),
            ("Image Count", result.stats.image_count),
            ("Table Count", result.stats.table_count),
            ("Structured Data Count", result.stats.structured_data_count),
        ]
        for prop, val in overview_rows:
            ws_overview.append([prop, val])
        cls._autofit_columns(ws_overview, 60)

        # 2. Text Sheet
        ws_text = wb.create_sheet(title="Text")
        ws_text.append(["Paragraph Index", "Extracted Paragraph Text"])
        cls._apply_header_style(ws_text, 2)
        for idx, p in enumerate(result.text.paragraphs, start=1):
            ws_text.append([idx, sanitize_for_spreadsheet(p)])
        cls._autofit_columns(ws_text, 80)

        # 3. Headings Sheet
        ws_headings = wb.create_sheet(title="Headings")
        ws_headings.append(["Index", "Level", "Tag", "Text"])
        cls._apply_header_style(ws_headings, 4)
        for h in result.headings:
            ws_headings.append([h.index, h.level, f"h{h.level}", sanitize_for_spreadsheet(h.text)])
        cls._autofit_columns(ws_headings, 60)

        # 4. Links Sheet
        ws_links = wb.create_sheet(title="Links")
        ws_links.append(["Index", "Anchor Text", "Resolved URL", "Original Href", "Type", "Internal", "Rel", "Target"])
        cls._apply_header_style(ws_links, 8)
        for link in result.links:
            ws_links.append(
                [
                    link.index,
                    sanitize_for_spreadsheet(link.text),
                    sanitize_for_spreadsheet(link.resolved_url),
                    sanitize_for_spreadsheet(link.href),
                    link.link_type,
                    link.is_internal,
                    " ".join(link.rel),
                    link.target or "",
                ]
            )
        cls._autofit_columns(ws_links, 50)

        # 5. Images Sheet
        ws_images = wb.create_sheet(title="Images")
        ws_images.append(["Index", "Resolved URL", "Alt Text", "Title", "Width", "Height", "Loading"])
        cls._apply_header_style(ws_images, 7)
        for img in result.images:
            ws_images.append(
                [
                    img.index,
                    sanitize_for_spreadsheet(img.resolved_url),
                    sanitize_for_spreadsheet(img.alt),
                    sanitize_for_spreadsheet(img.title),
                    img.width or "",
                    img.height or "",
                    img.loading or "",
                ]
            )
        cls._autofit_columns(ws_images, 50)

        # 6. Tables Sheet
        ws_tables = wb.create_sheet(title="Tables")
        ws_tables.append(["Table Index", "Caption", "Row / Header Index", "Cell Data"])
        cls._apply_header_style(ws_tables, 4)
        for table in result.tables:
            caption = sanitize_for_spreadsheet(table.caption or f"Table {table.index}")
            if table.headers:
                ws_tables.append(
                    [table.index, caption, "Headers", " | ".join(sanitize_for_spreadsheet(h) for h in table.headers)]
                )
            for r_idx, row in enumerate(table.rows, start=1):
                ws_tables.append(
                    [table.index, caption, f"Row {r_idx}", " | ".join(sanitize_for_spreadsheet(c) for c in row)]
                )
        cls._autofit_columns(ws_tables, 70)

        # 7. Metadata Sheet
        ws_meta = wb.create_sheet(title="Metadata")
        ws_meta.append(["Category", "Key", "Value"])
        cls._apply_header_style(ws_meta, 3)
        for k, v in result.metadata.standard.items():
            ws_meta.append(["standard", sanitize_for_spreadsheet(k), sanitize_for_spreadsheet(v)])
        for k, v in result.metadata.open_graph.items():
            ws_meta.append(["open_graph", sanitize_for_spreadsheet(k), sanitize_for_spreadsheet(v)])
        for k, v in result.metadata.twitter_card.items():
            ws_meta.append(["twitter_card", sanitize_for_spreadsheet(k), sanitize_for_spreadsheet(v)])
        cls._autofit_columns(ws_meta, 50)

        # 8. Structured Data Sheet
        ws_structured = wb.create_sheet(title="Structured Data")
        ws_structured.append(["Entry Index", "Type (@type)", "Parsed JSON-LD Payload"])
        cls._apply_header_style(ws_structured, 3)
        for idx, item in enumerate(result.structured_data, start=1):
            schema_type = item.get("@type", "Unknown") if isinstance(item, dict) else "Unknown"
            ws_structured.append([idx, schema_type, json.dumps(item, indent=2)])
        cls._autofit_columns(ws_structured, 70)

        out = io.BytesIO()
        wb.save(out)
        return out.getvalue()

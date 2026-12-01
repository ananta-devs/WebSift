import html
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.result import ScrapingResult


class PdfExporter:
    """Generates an executive, styled PDF report of the scraping results."""

    @classmethod
    def export(cls, result: ScrapingResult) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40,
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=6,
        )

        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#475569"),
            spaceAfter=12,
        )

        section_heading = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=12,
            spaceAfter=6,
        )

        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155"),
            spaceAfter=8,
        )

        meta_label_style = ParagraphStyle(
            "MetaLabel",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
            fontName="Helvetica-Bold",
            textColor=colors.HexColor("#1E293B"),
        )

        meta_val_style = ParagraphStyle(
            "MetaVal",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#475569"),
        )

        story = []

        # Header Title
        title_text = html.escape(result.page_info.title or "WebSift Extraction Report")
        story.append(Paragraph(title_text, title_style))

        # Subtitle URL & Timestamp
        sub_text = (
            f"<b>Source URL:</b> {html.escape(result.page_info.final_url)}<br/>"
            f"<b>Scraped at:</b> {result.page_info.fetch_timestamp} &nbsp;|&nbsp; "
            f"<b>Duration:</b> {result.page_info.duration_seconds}s &nbsp;|&nbsp; "
            f"<b>HTTP Status:</b> {result.page_info.http_status}"
        )
        story.append(Paragraph(sub_text, subtitle_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CBD5E1"), spaceAfter=12))

        # Metrics Table
        stats_data = [
            [
                Paragraph("<b>Words</b>", meta_label_style),
                Paragraph(str(result.stats.word_count), meta_val_style),
                Paragraph("<b>Headings</b>", meta_label_style),
                Paragraph(str(result.stats.heading_count), meta_val_style),
            ],
            [
                Paragraph("<b>Total Links</b>", meta_label_style),
                Paragraph(str(result.stats.link_count), meta_val_style),
                Paragraph("<b>Internal Links</b>", meta_label_style),
                Paragraph(str(result.stats.internal_link_count), meta_val_style),
            ],
            [
                Paragraph("<b>Images</b>", meta_label_style),
                Paragraph(str(result.stats.image_count), meta_val_style),
                Paragraph("<b>Tables</b>", meta_label_style),
                Paragraph(str(result.stats.table_count), meta_val_style),
            ],
        ]
        stats_table = Table(stats_data, colWidths=[100, 150, 100, 150])
        stats_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(stats_table)
        story.append(Spacer(1, 14))

        # Headings Outline
        if result.headings:
            story.append(Paragraph("Document Structure (Headings)", section_heading))
            for h in result.headings[:15]:  # Outline of top 15 headings
                indent = "&nbsp;" * ((h.level - 1) * 4)
                h_text = f"{indent}<b>[H{h.level}]</b> {html.escape(h.text)}"
                story.append(Paragraph(h_text, body_style))
            story.append(Spacer(1, 10))

        # Main Extracted Text
        story.append(Paragraph("Main Extracted Content", section_heading))
        if result.text.paragraphs:
            for p in result.text.paragraphs[:25]:  # Include up to 25 primary paragraphs
                clean_p = html.escape(p)
                story.append(Paragraph(clean_p, body_style))
        elif result.text.main_text:
            clean_text = html.escape(result.text.main_text[:3000])
            story.append(Paragraph(clean_text, body_style))
        else:
            story.append(Paragraph("<i>No readable body text extracted from this page.</i>", body_style))

        doc.build(story)
        return buffer.getvalue()

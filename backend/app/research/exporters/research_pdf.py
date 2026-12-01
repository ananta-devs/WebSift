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

from app.research.schemas import ResearchResultSchema


class ResearchPdfExporter:
    @classmethod
    def export(cls, result: ResearchResultSchema) -> bytes:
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
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=4,
        )

        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#475569"),
            spaceAfter=12,
        )

        h2_style = ParagraphStyle(
            "SectionH2",
            parent=styles["Heading2"],
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=14,
            spaceAfter=8,
        )

        body_style = ParagraphStyle(
            "FindingBody",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155"),
            spaceAfter=6,
        )

        ParagraphStyle(
            "CitationBadge",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#2563EB"),
            fontName="Helvetica-Bold",
        )

        story = []

        # Header
        clean_query = html.escape(result.query)
        story.append(Paragraph("WebSift Topic Research Report", title_style))
        story.append(
            Paragraph(
                f"Topic: <b>{clean_query}</b> &bull; Provider: {result.overview.provider} &bull; Generated: {str(result.overview.created_at)[:19]}",
                subtitle_style,
            )
        )
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CBD5E1"), spaceAfter=10))

        # Metrics Table
        metrics_data = [
            ["Metric", "Value", "Metric", "Value"],
            ["Discovered Candidates", str(result.overview.candidates_found), "Selected Sources", str(result.overview.sources_selected)],
            ["Successfully Scraped", str(result.overview.sources_scraped), "Restricted / Failed", f"{result.overview.sources_restricted} / {result.overview.sources_failed}"],
            ["Extracted Evidence", str(result.overview.evidence_count), "Search Category", result.overview.category.capitalize()],
        ]
        t = Table(metrics_data, colWidths=[130, 130, 130, 140])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ]
            )
        )
        story.append(t)
        story.append(Spacer(1, 10))

        # Findings Section
        story.append(Paragraph("Key Extractive Findings", h2_style))
        if result.findings:
            for idx, f in enumerate(result.findings[:10], start=1):
                clean_text = html.escape(f.text)
                clean_src = html.escape(f.source_title)
                cite = f"<b>[{f.citation_identifier}]</b>"
                p_text = f"{idx}. {clean_text} {cite} — <i>{clean_src}</i>"
                story.append(Paragraph(p_text, body_style))
                story.append(Spacer(1, 3))
        else:
            story.append(Paragraph("No evidence passages extracted for this topic query.", body_style))

        story.append(Spacer(1, 8))

        # Sources / References Section
        story.append(Paragraph("Sources & Citations Index", h2_style))
        source_rows = [["ID", "Status", "Domain", "Title & Link"]]
        for s in result.sources:
            s_title = html.escape(s.title[:65])
            s_url = s.final_url or s.original_url
            link_html = f'<a href="{s_url}" color="#2563EB"><u>{s_title}</u></a>'
            source_rows.append(
                [
                    s.source_identifier,
                    s.scraping_status,
                    s.domain,
                    Paragraph(link_html, body_style),
                ]
            )

        t_sources = Table(source_rows, colWidths=[35, 80, 100, 315])
        t_sources.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(t_sources)

        story.append(Spacer(1, 14))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E2E8F0"), spaceAfter=6))
        story.append(
            Paragraph(
                "<i>Note: All findings in this report are deterministically extracted from live source content. No synthetic claims or generative artificial intelligence was used.</i>",
                subtitle_style,
            )
        )

        doc.build(story)
        return buffer.getvalue()

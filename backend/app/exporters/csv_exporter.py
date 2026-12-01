import csv
import io

from app.schemas.result import ScrapingResult
from app.security.sanitizer import sanitize_for_spreadsheet


class CsvExporter:
    @staticmethod
    def export_links(result: ScrapingResult) -> str:
        output = io.StringIO()
        output.write("\ufeff")  # UTF-8 BOM for Excel
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Index", "Anchor Text", "Resolved URL", "Original Href", "Type", "Internal", "Rel", "Target"])
        for link in result.links:
            writer.writerow(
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
        return output.getvalue()

    @staticmethod
    def export_images(result: ScrapingResult) -> str:
        output = io.StringIO()
        output.write("\ufeff")  # UTF-8 BOM for Excel
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Index", "Resolved URL", "Alt Text", "Title", "Width", "Height", "Loading"])
        for img in result.images:
            writer.writerow(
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
        return output.getvalue()

    @staticmethod
    def export_headings(result: ScrapingResult) -> str:
        output = io.StringIO()
        output.write("\ufeff")  # UTF-8 BOM for Excel
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Index", "Level", "Heading Tag", "Text"])
        for h in result.headings:
            writer.writerow(
                [
                    h.index,
                    h.level,
                    f"h{h.level}",
                    sanitize_for_spreadsheet(h.text),
                ]
            )
        return output.getvalue()

    @staticmethod
    def export_tables(result: ScrapingResult) -> str:
        output = io.StringIO()
        output.write("\ufeff")  # UTF-8 BOM for Excel
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        for table in result.tables:
            writer.writerow([f"--- Table {table.index}: {sanitize_for_spreadsheet(table.caption or '')} ---"])
            if table.headers:
                writer.writerow([sanitize_for_spreadsheet(h) for h in table.headers])
            for row in table.rows:
                writer.writerow([sanitize_for_spreadsheet(cell) for cell in row])
            writer.writerow([])
        return output.getvalue()

    @staticmethod
    def export_metadata(result: ScrapingResult) -> str:
        output = io.StringIO()
        output.write("\ufeff")  # UTF-8 BOM for Excel
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Category", "Key", "Value"])
        for k, v in result.metadata.standard.items():
            writer.writerow(["standard", sanitize_for_spreadsheet(k), sanitize_for_spreadsheet(v)])
        for k, v in result.metadata.open_graph.items():
            writer.writerow(["open_graph", sanitize_for_spreadsheet(k), sanitize_for_spreadsheet(v)])
        for k, v in result.metadata.twitter_card.items():
            writer.writerow(["twitter_card", sanitize_for_spreadsheet(k), sanitize_for_spreadsheet(v)])
        return output.getvalue()

    @staticmethod
    def export_paragraphs(result: ScrapingResult) -> str:
        output = io.StringIO()
        output.write("\ufeff")  # UTF-8 BOM for Excel
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Index", "Paragraph Text"])
        for idx, p in enumerate(result.text.paragraphs, start=1):
            writer.writerow([idx, sanitize_for_spreadsheet(p)])
        return output.getvalue()

    @classmethod
    def export_all_datasets(cls, result: ScrapingResult) -> dict[str, str]:
        return {
            "paragraphs.csv": cls.export_paragraphs(result),
            "links.csv": cls.export_links(result),
            "images.csv": cls.export_images(result),
            "headings.csv": cls.export_headings(result),
            "tables.csv": cls.export_tables(result),
            "metadata.csv": cls.export_metadata(result),
        }

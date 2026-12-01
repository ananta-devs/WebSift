import io
import zipfile

from app.exporters.csv_exporter import CsvExporter
from app.exporters.json_exporter import JsonExporter
from app.exporters.pdf_exporter import PdfExporter
from app.exporters.text_exporter import TextExporter
from app.exporters.xlsx_exporter import XlsxExporter
from app.schemas.result import ScrapingResult


class ZipExporter:
    """Creates a comprehensive ZIP bundle encompassing all available export formats."""

    @classmethod
    def export(cls, result: ScrapingResult) -> bytes:
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            # 1. JSON
            zf.writestr("result.json", JsonExporter.export(result))

            # 2. XLSX
            zf.writestr("data.xlsx", XlsxExporter.export(result))

            # 3. PDF
            zf.writestr("report.pdf", PdfExporter.export(result))

            # 4. Markdown & Plain Text
            zf.writestr("content.md", TextExporter.export_markdown(result))
            zf.writestr("content.txt", TextExporter.export_txt(result))

            # 5. Reader HTML
            zf.writestr("reader.html", TextExporter.export_html(result))

            # 6. CSV Datasets
            csv_files = CsvExporter.export_all_datasets(result)
            for filename, csv_content in csv_files.items():
                zf.writestr(f"csv/{filename}", csv_content)

        return zip_buffer.getvalue()

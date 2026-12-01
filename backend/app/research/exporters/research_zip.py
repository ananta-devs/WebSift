import io
import zipfile

from app.research.exporters.research_csv import ResearchCsvExporter
from app.research.exporters.research_json import ResearchJsonExporter
from app.research.exporters.research_pdf import ResearchPdfExporter
from app.research.exporters.research_text import ResearchTextExporter
from app.research.exporters.research_xlsx import ResearchXlsxExporter
from app.research.schemas import ResearchResultSchema


class ResearchZipExporter:
    @staticmethod
    def export(result: ResearchResultSchema) -> bytes:
        zip_buf = io.BytesIO()

        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. JSON
            zf.writestr("research_result.json", ResearchJsonExporter.export(result))

            # 2. Markdown
            zf.writestr("report.md", ResearchTextExporter.export_markdown(result))

            # 3. Plain Text
            zf.writestr("report.txt", ResearchTextExporter.export_txt(result))

            # 4. HTML
            zf.writestr("report.html", ResearchTextExporter.export_html(result))

            # 5. CSV Datasets
            csv_datasets = ResearchCsvExporter.export_all_datasets(result)
            for fname, cdata in csv_datasets.items():
                zf.writestr(f"csv/{fname}", cdata)

            # 6. XLSX
            zf.writestr("research_data.xlsx", ResearchXlsxExporter.export(result))

            # 7. PDF Report
            try:
                pdf_bytes = ResearchPdfExporter.export(result)
                zf.writestr("research_report.pdf", pdf_bytes)
            except Exception:
                pass

        return zip_buf.getvalue()

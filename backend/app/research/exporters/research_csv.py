import csv
import io

from app.research.schemas import ResearchResultSchema
from app.security.sanitizer import sanitize_for_spreadsheet


class ResearchCsvExporter:
    @staticmethod
    def export_candidates(result: ResearchResultSchema) -> str:
        output = io.StringIO()
        output.write("\ufeff")
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Rank", "Title", "URL", "Domain", "Engine", "Published", "Selected", "Snippet"])
        for cand in result.candidates:
            writer.writerow(
                [
                    cand.original_rank,
                    sanitize_for_spreadsheet(cand.title),
                    sanitize_for_spreadsheet(cand.url),
                    sanitize_for_spreadsheet(cand.domain),
                    cand.source_engine or cand.provider,
                    cand.published_at or "",
                    cand.is_selected,
                    sanitize_for_spreadsheet(cand.snippet or ""),
                ]
            )
        return output.getvalue()

    @staticmethod
    def export_sources(result: ResearchResultSchema) -> str:
        output = io.StringIO()
        output.write("\ufeff")
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(
            [
                "Source ID",
                "Title",
                "Original URL",
                "Final URL",
                "Domain",
                "Status",
                "Method",
                "HTTP Status",
                "Robots",
                "Published",
                "Error",
            ]
        )
        for src in result.sources:
            writer.writerow(
                [
                    src.source_identifier,
                    sanitize_for_spreadsheet(src.title),
                    sanitize_for_spreadsheet(src.original_url),
                    sanitize_for_spreadsheet(src.final_url or src.original_url),
                    src.domain,
                    src.scraping_status,
                    src.extraction_method or "",
                    src.http_status or "",
                    src.robots_decision or "",
                    src.published_at or "",
                    sanitize_for_spreadsheet(src.extraction_error or ""),
                ]
            )
        return output.getvalue()

    @staticmethod
    def export_source_metadata(result: ResearchResultSchema) -> str:
        output = io.StringIO()
        output.write("\ufeff")
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(
            [
                "Source ID",
                "Domain",
                "Canonical URL",
                "Author",
                "Published At",
                "Retrieved At",
                "Search Provider",
                "Original Rank",
                "Robots Decision",
                "HTTP Status",
            ]
        )
        for src in result.sources:
            writer.writerow(
                [
                    src.source_identifier,
                    src.domain,
                    sanitize_for_spreadsheet(src.canonical_url or ""),
                    sanitize_for_spreadsheet(src.author or ""),
                    src.published_at or "",
                    str(src.retrieved_at) if src.retrieved_at else "",
                    src.search_provider,
                    src.original_rank,
                    src.robots_decision or "",
                    src.http_status or "",
                ]
            )
        return output.getvalue()

    @staticmethod
    def export_findings(result: ResearchResultSchema) -> str:
        output = io.StringIO()
        output.write("\ufeff")
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(["Citation", "Source Title", "Source URL", "Relevance Score", "Section", "Finding Text"])
        for finding in result.findings:
            writer.writerow(
                [
                    finding.citation_identifier,
                    sanitize_for_spreadsheet(finding.source_title),
                    sanitize_for_spreadsheet(finding.source_url),
                    finding.relevance_score,
                    sanitize_for_spreadsheet(finding.section_heading or ""),
                    sanitize_for_spreadsheet(finding.text),
                ]
            )
        return output.getvalue()

    @staticmethod
    def export_all_datasets(result: ResearchResultSchema) -> dict[str, str]:
        findings_csv = ResearchCsvExporter.export_findings(result)
        return {
            "search_candidates.csv": ResearchCsvExporter.export_candidates(result),
            "sources.csv": ResearchCsvExporter.export_sources(result),
            "source_metadata.csv": ResearchCsvExporter.export_source_metadata(result),
            "evidence_passages.csv": findings_csv,
            "findings.csv": findings_csv,
        }

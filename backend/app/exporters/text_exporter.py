from app.schemas.result import ScrapingResult


class TextExporter:
    @staticmethod
    def export_txt(result: ScrapingResult) -> str:
        lines = [
            f"TITLE: {result.page_info.title}",
            f"URL: {result.page_info.final_url}",
            f"DATE: {result.page_info.fetch_timestamp}",
            f"HTTP STATUS: {result.page_info.http_status}",
            f"EXTRACTION METHOD: {result.page_info.extraction_method}",
            "=" * 70,
            "",
            "--- MAIN EXTRACTED CONTENT ---",
            "",
            result.text.main_text,
            "",
            "=" * 70,
            "--- HEADINGS ---",
            "",
        ]
        for h in result.headings:
            indent = "  " * (h.level - 1)
            lines.append(f"{indent}[H{h.level}] {h.text}")

        lines.extend(
            [
                "",
                "=" * 70,
                "--- OUTGOING LINKS ---",
                "",
            ]
        )
        for link in result.links:
            lines.append(f"- {link.text or '[No anchor text]'}: {link.resolved_url}")

        return "\n".join(lines)

    @staticmethod
    def export_markdown(result: ScrapingResult) -> str:
        md = [
            "---",
            f'title: "{result.page_info.title}"',
            f'url: "{result.page_info.final_url}"',
            f'scraped_at: "{result.page_info.fetch_timestamp}"',
            f"http_status: {result.page_info.http_status}",
            f"word_count: {result.stats.word_count}",
            "---",
            "",
            f"# {result.page_info.title or 'WebSift Extraction'}",
            "",
            f"> Source: [{result.page_info.final_url}]({result.page_info.final_url})  ",
            f"> Scraped: {result.page_info.fetch_timestamp} | HTTP Status: {result.page_info.http_status}",
            "",
            "## Summary Metrics",
            "",
            f"- **Word Count:** {result.stats.word_count}",
            f"- **Headings:** {result.stats.heading_count}",
            f"- **Total Links:** {result.stats.link_count} ({result.stats.internal_link_count} internal, {result.stats.external_link_count} external)",
            f"- **Images:** {result.stats.image_count}",
            f"- **Tables:** {result.stats.table_count}",
            "",
            "## Main Content",
            "",
        ]

        if result.text.paragraphs:
            for p in result.text.paragraphs:
                md.append(f"{p}\n")
        else:
            md.append(result.text.main_text or "*No content extracted.*")

        if result.headings:
            md.extend(["", "## Headings Outline", ""])
            for h in result.headings:
                indent = "  " * (h.level - 1)
                md.append(f"{indent}- **H{h.level}:** {h.text}")

        if result.links:
            md.extend(["", "## Discovered Links (Sample)", ""])
            for link in result.links[:50]:
                anchor = link.text or link.resolved_url
                md.append(f"- [{anchor}]({link.resolved_url})")

        return "\n".join(md)

    @staticmethod
    def export_html(result: ScrapingResult) -> str:
        return f"""<!DOCTYPE html>
<html lang="{result.page_info.language or "en"}">
<head>
  <meta charset="utf-8">
  <title>{result.page_info.title or "WebSift Extracted Content"}</title>
  <meta name="description" content="{result.page_info.meta_description or ""}">
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      max-width: 800px;
      margin: 40px auto;
      padding: 0 20px;
      line-height: 1.6;
      color: #1e293b;
    }}
    header {{ border-bottom: 2px solid #e2e8f0; padding-bottom: 20px; margin-bottom: 30px; }}
    h1 {{ font-size: 2rem; color: #0f172a; }}
    .meta {{ font-size: 0.875rem; color: #64748b; }}
    .content {{ margin-top: 20px; }}
    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
    th, td {{ border: 1px solid #cbd5e1; padding: 8px 12px; text-align: left; }}
    th {{ background: #f8fafc; font-weight: 600; }}
  </style>
</head>
<body>
  <header>
    <h1>{result.page_info.title or "Extracted Webpage"}</h1>
    <div class="meta">
      <strong>Source:</strong> <a href="{result.page_info.final_url}">{result.page_info.final_url}</a><br>
      <strong>Scraped on:</strong> {result.page_info.fetch_timestamp} | <strong>Status:</strong> {result.page_info.http_status}
    </div>
  </header>
  <main class="content">
    {result.sanitized_html}
  </main>
</body>
</html>
"""

from bs4 import BeautifulSoup

from app.engine.base import RawFetchResult
from app.extractors.headings import HeadingsExtractor
from app.extractors.images import ImagesExtractor
from app.extractors.links import LinksExtractor
from app.extractors.metadata import MetadataExtractor
from app.extractors.pipeline import ExtractionPipeline
from app.extractors.structured import StructuredDataExtractor
from app.extractors.tables import TablesExtractor
from app.extractors.text import TextExtractor

SAMPLE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>Sample Article Title - WebSift</title>
    <meta name="description" content="This is an article description for testing purposes.">
    <meta property="og:title" content="OG Sample Title">
    <meta property="og:description" content="OG Description">
    <meta name="twitter:card" content="summary_large_image">
    <link rel="canonical" href="https://example.com/canonical-article">
    <script type="application/ld+json">
    {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": "Sample Article Headline",
        "author": {
            "@type": "Person",
            "name": "Alice Smith"
        }
    }
    </script>
</head>
<body>
    <header>
        <nav><a href="/home">Home Navigation Link</a></nav>
    </header>

    <main>
        <h1>Main Article Heading</h1>
        <p>This is the first comprehensive paragraph describing the core findings of our research.</p>

        <h2>Subheading Level Two</h2>
        <p>Another substantive paragraph detailing intermediate data points and statistical trends.</p>

        <h3>Nested Deep Heading</h3>
        <p>A third paragraph providing crucial conclusions and actionable next steps.</p>

        <a href="/relative-link" rel="nofollow" target="_blank">Internal Relative Link</a>
        <a href="https://external-domain.org/resource" rel="noopener">External Target Link</a>

        <img src="/assets/chart.png" alt="Data Trends Chart" width="600" height="400" loading="lazy" srcset="/assets/chart-300.png 300w, /assets/chart-600.png 600w">

        <table id="results-table">
            <caption>Experiment Measurement Results</caption>
            <thead>
                <tr><th>Metric Name</th><th>Observed Value</th><th>Status</th></tr>
            </thead>
            <tbody>
                <tr><td>Accuracy</td><td>98.5%</td><td>Optimal</td></tr>
                <tr><td>Latency</td><td>12ms</td><td>Passing</td></tr>
            </tbody>
        </table>

        <article>
            <p>Dedicated article content block for testing specific article extraction.</p>
            <ul>
                <li>Important key milestone one</li>
                <li>Critical action recommendation two</li>
            </ul>
        </article>
    </main>

    <footer>
        <p>Copyright 2026 WebSift Inc. All rights reserved.</p>
    </footer>
</body>
</html>
"""


def test_metadata_extractor():
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    meta = MetadataExtractor.extract(soup)
    assert meta.canonical == "https://example.com/canonical-article"
    assert meta.open_graph.get("og:title") == "OG Sample Title"
    assert meta.standard.get("description") == "This is an article description for testing purposes."
    assert meta.twitter_card.get("twitter:card") == "summary_large_image"


def test_text_extractor():
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    text_data = TextExtractor.extract(soup)
    assert text_data.word_count > 30
    assert len(text_data.paragraphs) >= 3
    assert len(text_data.list_items) == 2
    assert "Important key milestone one" in text_data.list_items
    assert text_data.article_content is not None
    assert "Dedicated article content" in text_data.article_content
    assert "Home Navigation Link" not in text_data.paragraphs  # Nav stripped from paragraphs
    assert "Copyright" not in text_data.paragraphs             # Footer stripped


def test_headings_extractor():
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    headings = HeadingsExtractor.extract(soup)
    assert len(headings) == 3
    assert headings[0].level == 1
    assert headings[0].text == "Main Article Heading"
    assert headings[1].level == 2
    assert headings[1].text == "Subheading Level Two"
    assert headings[2].level == 3
    assert headings[2].text == "Nested Deep Heading"


def test_links_extractor():
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    links = LinksExtractor.extract(soup, "https://example.com/article")
    assert len(links) >= 3
    # Check internal link
    rel_link = next(lnk for lnk in links if "relative-link" in lnk.href)
    assert rel_link.resolved_url == "https://example.com/relative-link"
    assert rel_link.is_internal is True
    assert rel_link.link_type == "internal"
    assert "nofollow" in rel_link.rel
    assert rel_link.target == "_blank"

    # Check external link
    ext_link = next(lnk for lnk in links if "external-domain.org" in lnk.href)
    assert ext_link.is_internal is False
    assert ext_link.link_type == "external"
    assert ext_link.resolved_url == "https://external-domain.org/resource"


def test_images_extractor():
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    images = ImagesExtractor.extract(soup, "https://example.com/article")
    assert len(images) == 1
    img = images[0]
    assert img.resolved_url == "https://example.com/assets/chart.png"
    assert img.alt == "Data Trends Chart"
    assert img.width == 600
    assert img.height == 400
    assert img.loading == "lazy"
    assert len(img.srcset) == 2
    assert "https://example.com/assets/chart-300.png" in img.srcset


def test_tables_extractor():
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    tables = TablesExtractor.extract(soup)
    assert len(tables) == 1
    t = tables[0]
    assert t.caption == "Experiment Measurement Results"
    assert t.headers == ["Metric Name", "Observed Value", "Status"]
    assert len(t.rows) == 2
    assert t.rows[0] == ["Accuracy", "98.5%", "Optimal"]
    assert t.rows[1] == ["Latency", "12ms", "Passing"]


def test_structured_data_extractor():
    soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
    data = StructuredDataExtractor.extract(soup)
    assert len(data) == 1
    assert data[0]["@type"] == "Article"
    assert data[0]["headline"] == "Sample Article Headline"
    assert data[0]["author"]["name"] == "Alice Smith"


def test_full_pipeline_process():
    raw = RawFetchResult(
        requested_url="https://example.com/article",
        final_url="https://example.com/canonical-article",
        status_code=200,
        content_type="text/html; charset=utf-8",
        html_content=SAMPLE_HTML,
        duration_seconds=0.45,
        engine_used="static",
    )
    result = ExtractionPipeline.process("job-uuid-1234", raw, robots_decision="allowed")

    assert result.job_id == "job-uuid-1234"
    assert result.page_info.title == "Sample Article Title - WebSift"
    assert result.page_info.domain == "example.com"
    assert result.page_info.language == "en"
    assert result.stats.heading_count == 3
    assert result.stats.table_count == 1
    assert result.stats.image_count == 1
    assert result.stats.structured_data_count == 1
    assert len(result.sanitized_html) > 0
    assert "<script" not in result.sanitized_html

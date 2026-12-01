from app.research.evidence import (
    calculate_passage_relevance,
    extract_evidence_from_sources,
)
from app.research.schemas import ResearchSourceSchema


def test_passage_relevance_calculation():
    query = "Machine Learning in Healthcare"

    # Highly relevant passage
    passage_high = (
        "Machine learning in healthcare has revolutionized medical imaging, clinical diagnosis, "
        "and patient risk stratification across modern hospital systems."
    )
    score_high = calculate_passage_relevance(query, passage_high)
    assert score_high > 0.5

    # Completely unrelated passage
    passage_low = (
        "Chocolate chip cookies require unsalted butter, granulated sugar, all-purpose flour, "
        "and pure vanilla extract baked at 350 degrees Fahrenheit."
    )
    score_low = calculate_passage_relevance(query, passage_low)
    assert score_low == 0.0

    # Partial match
    passage_mid = "Machine learning algorithms optimize supply chain logistics and vehicle routing."
    score_mid = calculate_passage_relevance(query, passage_mid)
    assert 0.1 < score_mid < score_high


def test_extract_evidence_and_citations():
    sources = [
        ResearchSourceSchema(
            id=1,
            source_identifier="S1",
            title="Healthcare AI Breakthroughs",
            original_url="https://example.com/ai-health",
            domain="example.com",
            search_provider="searxng",
            original_rank=1,
            scraping_status="scraped",
            extracted_data={
                "text": {
                    "paragraphs": [
                        "Machine learning models accurately detect diabetic retinopathy from retinal scans.",
                        "Machine learning algorithms assist clinicians in predicting patient readmission rates.",
                        "Too short",
                    ]
                },
                "headings": [{"text": "Clinical Diagnostics"}],
            },
        ),
        ResearchSourceSchema(
            id=2,
            source_identifier="S2",
            title="Hospital Tech Survey",
            original_url="https://hospitaltech.org/survey",
            domain="hospitaltech.org",
            search_provider="searxng",
            original_rank=2,
            scraping_status="scraped",
            extracted_data={
                "text": {
                    "paragraphs": [
                        # Near-duplicate of S1 first passage
                        "Machine learning models detect diabetic retinopathy accurately from retinal scans.",
                        "Healthcare organizations adopt automated workflows to lower operating costs.",
                    ]
                },
                "headings": [{"text": "Executive Summary"}],
            },
        ),
        ResearchSourceSchema(
            id=3,
            source_identifier="S3",
            title="Disallowed Site",
            original_url="https://blocked.com/ai",
            domain="blocked.com",
            search_provider="searxng",
            original_rank=3,
            scraping_status="robots_disallowed",
            extracted_data=None,
        ),
    ]

    all_evidence, findings = extract_evidence_from_sources(
        query="Machine Learning Healthcare",
        sources=sources,
    )

    assert len(all_evidence) >= 2
    # Verify citations
    citations = {e.citation_identifier for e in all_evidence}
    assert "S1" in citations
    # Verify S3 was excluded because scraping_status was robots_disallowed
    assert "S3" not in citations

    for f in findings:
        assert f.citation_identifier in ("S1", "S2")
        assert f.source_url.startswith("https://")
        assert f.relevance_score > 0

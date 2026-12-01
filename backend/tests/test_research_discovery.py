import pytest

from app.research.discovery import (
    QueryValidationError,
    normalize_discovered_url,
    process_and_select_candidates,
    validate_and_normalize_query,
)
from app.research.search.base import RawSearchResult


def test_query_validation():
    # Valid queries
    assert validate_and_normalize_query("AI") == "AI"
    assert validate_and_normalize_query("  Machine   Learning   ") == "Machine Learning"
    assert validate_and_normalize_query("কৃত্রিম বুদ্ধিমত্তা") == "কৃত্রিম বুদ্ধিমত্তা"
    assert validate_and_normalize_query("क्लाइमेट चेंज") == "क्लाइमेट चेंज"

    # Invalid queries
    with pytest.raises(QueryValidationError):
        validate_and_normalize_query("")
    with pytest.raises(QueryValidationError):
        validate_and_normalize_query("   ")
    with pytest.raises(QueryValidationError):
        validate_and_normalize_query("a")
    with pytest.raises(QueryValidationError):
        validate_and_normalize_query("x" * 501)


def test_url_normalization_tracking_and_fragments():
    url1 = "https://example.com/article?utm_source=twitter&utm_medium=social#section-1"
    norm1 = normalize_discovered_url(url1)
    assert norm1 == "https://example.com/article"

    url2 = "http://example.com:80/path/?gclid=12345&fbclid=67890"
    norm2 = normalize_discovered_url(url2)
    assert norm2 == "http://example.com/path"

    url3 = "https://example.com:443/search?b=2&a=1"
    norm3 = normalize_discovered_url(url3)
    assert norm3 == "https://example.com/search?a=1&b=2"


def test_candidate_deduplication_and_ssrf_safety():
    raw_results = [
        RawSearchResult(
            title="Clean Energy 1",
            url="https://cleanenergy.org/guide?utm_source=rss",
            snippet="First snippet",
            engine="searxng",
            original_rank=1,
        ),
        # Duplicate of above (same normalized URL)
        RawSearchResult(
            title="Clean Energy 1 Duplicate",
            url="https://cleanenergy.org/guide?utm_medium=email#comments",
            snippet="Second snippet",
            engine="searxng",
            original_rank=2,
        ),
        # Malicious SSRF target injected by rogue engine
        RawSearchResult(
            title="SSRF Attack Target",
            url="http://169.254.169.254/latest/meta-data/",
            snippet="AWS metadata exploit",
            engine="searxng",
            original_rank=3,
        ),
        # Loopback target
        RawSearchResult(
            title="Loopback Attack Target",
            url="http://localhost:8080/admin",
            snippet="Localhost exploit",
            engine="searxng",
            original_rank=4,
        ),
        # Valid distinct source
        RawSearchResult(
            title="Solar Innovations",
            url="https://solarinnovation.com/tech",
            snippet="Solar panel efficiency advances.",
            engine="searxng",
            original_rank=5,
        ),
    ]

    all_cands, selected_cands = process_and_select_candidates(
        raw_results=raw_results,
        provider_name="searxng",
        source_limit=5,
    )

    # 1 duplicate removed + 2 SSRF targets removed => 2 valid candidates
    assert len(all_cands) == 2
    assert all_cands[0].url == "https://cleanenergy.org/guide?utm_source=rss"
    assert all_cands[1].url == "https://solarinnovation.com/tech"
    assert len(selected_cands) == 2
    assert selected_cands[0].is_selected is True
    assert selected_cands[1].is_selected is True


def test_domain_diversity_selection():
    raw = [
        RawSearchResult(
            title=f"Article {i}",
            url=f"https://dominant-domain.com/page-{i}",
            snippet="Snippet",
            engine="searxng",
            original_rank=i,
        )
        for i in range(1, 6)
    ]
    raw.append(
        RawSearchResult(
            title="Diverse Article",
            url="https://other-publisher.org/news",
            snippet="Diverse snippet",
            engine="searxng",
            original_rank=6,
        )
    )

    all_cands, selected = process_and_select_candidates(
        raw_results=raw,
        provider_name="searxng",
        source_limit=4,
        max_per_domain=2,
    )

    # In top selection with max_per_domain=2, dominant-domain gets 2 slots and other-publisher gets 1 slot
    # Then slot 4 can be filled if needed
    domain_counts = {}
    for s in selected:
        domain_counts[s.domain] = domain_counts.get(s.domain, 0) + 1

    assert domain_counts.get("other-publisher.org") == 1
    assert len(selected) == 4

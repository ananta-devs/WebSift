import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.research.schemas import SearchCandidateSchema
from app.research.search.base import RawSearchResult
from app.security.ssrf import SSRFSecurityError, validate_and_normalize_url

TRACKING_QUERY_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gclid",
    "fbclid",
    "msclkid",
    "mc_eid",
    "_hsenc",
    "_hsmi",
    "ref",
    "source",
    "campaign",
}


class QueryValidationError(Exception):
    """Raised when user topic/query fails validation."""

    pass


def validate_and_normalize_query(query: str) -> str:
    """
    Validates user research query:
    - Rejects empty, whitespace-only, or overly short/long input.
    - Collapses consecutive whitespace characters.
    - Preserves Unicode characters (e.g. Hindi, Bengali, Spanish, etc.).
    """
    if not query or not isinstance(query, str):
        raise QueryValidationError("Search query cannot be empty.")

    # Collapse consecutive whitespace
    normalized = re.sub(r"\s+", " ", query).strip()

    if len(normalized) < 2:
        raise QueryValidationError("Search query must contain at least 2 characters.")

    if len(normalized) > 500:
        raise QueryValidationError("Search query exceeds maximum length of 500 characters.")

    return normalized


def normalize_discovered_url(raw_url: str) -> str:
    """
    Normalizes a discovered URL for deduplication:
    - Lowercases scheme and host.
    - Strips standard default ports (:80, :443).
    - Strips URL fragments (#anchor).
    - Removes known marketing/analytics tracking query parameters (utm_*, gclid, etc.).
    - Normalizes trailing slashes on bare paths.
    - Preserves meaningful query parameters in sorted order.
    """
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)

    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()

    # Strip default ports
    if scheme == "http" and netloc.endswith(":80"):
        netloc = netloc[:-3]
    elif scheme == "https" and netloc.endswith(":443"):
        netloc = netloc[:-4]

    # Normalize path
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")

    # Filter tracking query parameters
    query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
    filtered_pairs = [
        (k, v) for k, v in query_pairs if k.lower() not in TRACKING_QUERY_PARAMS
    ]
    # Sort query parameters for consistent deduplication
    filtered_pairs.sort(key=lambda x: x[0])
    new_query = urlencode(filtered_pairs)

    normalized = urlunparse((scheme, netloc, path, parsed.params, new_query, ""))
    return normalized


def process_and_select_candidates(
    raw_results: list[RawSearchResult],
    provider_name: str,
    source_limit: int = 8,
    max_per_domain: int = 3,
) -> tuple[list[SearchCandidateSchema], list[SearchCandidateSchema]]:
    """
    Processes raw search results:
    1. Validates destination safety via SSRF checks.
    2. Normalizes URL and removes duplicates, preserving best ranking.
    3. Selects top N candidate sources respecting domain diversity.
    Returns (all_candidates, selected_candidates).
    """
    seen_normalized_urls: set[str] = set()
    all_candidates: list[SearchCandidateSchema] = []
    valid_candidates: list[SearchCandidateSchema] = []

    for item in raw_results:
        raw_url = item.url.strip()

        # Destination SSRF Safety Check
        try:
            validate_and_normalize_url(raw_url)
        except SSRFSecurityError:
            # Drop unsafe/disallowed destination
            continue

        normalized = normalize_discovered_url(raw_url)
        if normalized in seen_normalized_urls:
            continue
        seen_normalized_urls.add(normalized)

        parsed = urlparse(normalized)
        domain = parsed.netloc.split(":")[0]

        candidate = SearchCandidateSchema(
            title=item.title,
            url=raw_url,
            normalized_url=normalized,
            domain=domain,
            snippet=item.snippet,
            provider=provider_name,
            source_engine=item.engine,
            original_rank=item.original_rank,
            language=item.language,
            published_at=item.published_date,
            is_selected=False,
        )
        all_candidates.append(candidate)
        valid_candidates.append(candidate)

    # Domain diversity source selection
    domain_counts: dict[str, int] = {}
    selected_candidates: list[SearchCandidateSchema] = []

    for cand in valid_candidates:
        if len(selected_candidates) >= source_limit:
            break

        count = domain_counts.get(cand.domain, 0)
        if count < max_per_domain:
            cand.is_selected = True
            domain_counts[cand.domain] = count + 1
            selected_candidates.append(cand)

    # If domain diversity limit left us below source_limit and we still have unselected candidates,
    # fill remaining slots up to source_limit
    if len(selected_candidates) < source_limit:
        for cand in valid_candidates:
            if len(selected_candidates) >= source_limit:
                break
            if not cand.is_selected:
                cand.is_selected = True
                selected_candidates.append(cand)

    return all_candidates, selected_candidates

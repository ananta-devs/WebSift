import math
import re
from collections import Counter

from app.research.schemas import EvidencePassageSchema, FindingItem, ResearchSourceSchema


def _tokenize(text: str) -> list[str]:
    """Extracts lowercase alphabetic words of length >= 2."""
    return re.findall(r"\b[a-zA-Z0-9_\u0900-\u097F\u0980-\u09FF]{2,}\b", text.lower())


def calculate_passage_relevance(query: str, passage: str) -> float:
    """
    Computes deterministic lexical and token overlap relevance score between
    the query and a text passage. Normalized between 0.0 and 1.0.
    """
    q_tokens = _tokenize(query)
    p_tokens = _tokenize(passage)

    if not q_tokens or not p_tokens:
        return 0.0

    q_counts = Counter(q_tokens)
    p_counts = Counter(p_tokens)

    # 1. Term overlap ratio
    unique_matches = sum(1 for t in q_counts if t in p_counts)
    coverage = unique_matches / len(q_counts)

    # 2. Term frequency / saturation
    freq_score = 0.0
    for term, q_cnt in q_counts.items():
        if term in p_counts:
            # Sub-linear term frequency scaling
            tf = p_counts[term]
            freq_score += math.log(1.0 + tf)

    # 3. Exact phrase match bonus
    phrase_bonus = 0.0
    clean_q = re.sub(r"\s+", " ", query.lower()).strip()
    clean_p = passage.lower()
    if clean_q in clean_p:
        phrase_bonus = 0.25

    raw_score = (coverage * 0.5) + (min(freq_score / (len(q_tokens) * 2), 0.25)) + phrase_bonus
    return round(min(max(raw_score, 0.0), 1.0), 3)


def _jaccard_similarity(text_a: str, text_b: str) -> float:
    set_a = set(_tokenize(text_a))
    set_b = set(_tokenize(text_b))
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def extract_evidence_from_sources(
    query: str,
    sources: list[ResearchSourceSchema],
    max_passages_per_source: int = 3,
    max_total_findings: int = 15,
) -> tuple[list[EvidencePassageSchema], list[FindingItem]]:
    """
    Analyzes paragraphs from scraped sources, scores relevance against research query,
    deduplicates near-identical passages, and assigns stable citation identifiers.
    Returns (evidence_passages, findings).
    """
    all_evidence: list[EvidencePassageSchema] = []
    seen_passage_texts: list[str] = []

    for src in sources:
        # Only extract evidence from sources that were successfully scraped or partially scraped
        if src.scraping_status not in ("scraped", "partial") or not src.extracted_data:
            continue

        raw_text_data = src.extracted_data.get("text", {})
        paragraphs = raw_text_data.get("paragraphs", [])
        headings = [h.get("text", "") for h in src.extracted_data.get("headings", []) if h.get("text")]

        candidate_passages: list[tuple[float, str, str | None, int]] = []

        for p_idx, p in enumerate(paragraphs):
            clean_p = p.strip()
            if len(clean_p) < 35:
                continue

            score = calculate_passage_relevance(query, clean_p)
            # Find nearest section heading if any
            section = headings[min(p_idx, len(headings) - 1)] if headings else None

            # Keep paragraphs with positive relevance or substantial length
            if score >= 0.15:
                candidate_passages.append((score, clean_p, section, p_idx))

        # Sort candidate passages by relevance descending
        candidate_passages.sort(key=lambda x: x[0], reverse=True)

        selected_for_source = 0
        for score, text, section, p_idx in candidate_passages:
            if selected_for_source >= max_passages_per_source:
                break

            # Deduplication across existing evidence
            is_dup = False
            for prev_text in seen_passage_texts:
                if _jaccard_similarity(text, prev_text) > 0.75:
                    is_dup = True
                    break

            if is_dup:
                continue

            seen_passage_texts.append(text)
            selected_for_source += 1

            evidence_item = EvidencePassageSchema(
                source_id=src.id,
                citation_identifier=src.source_identifier,
                passage_text=text,
                relevance_score=score,
                section_heading=section,
                paragraph_index=p_idx,
                source_url=src.final_url or src.original_url,
                source_title=src.title,
            )
            all_evidence.append(evidence_item)

    # Sort all evidence globally by relevance score
    all_evidence.sort(key=lambda x: x.relevance_score, reverse=True)

    # Construct top findings
    findings: list[FindingItem] = []
    for item in all_evidence[:max_total_findings]:
        findings.append(
            FindingItem(
                text=item.passage_text,
                citation_identifier=item.citation_identifier,
                citations=[item.citation_identifier],
                source_title=item.source_title or "Untitled Source",
                source_url=item.source_url or "",
                relevance_score=item.relevance_score,
                section_heading=item.section_heading,
            )
        )

    return all_evidence, findings

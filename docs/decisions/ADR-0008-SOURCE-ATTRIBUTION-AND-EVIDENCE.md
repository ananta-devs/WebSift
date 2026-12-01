# ADR-0008: Source Attribution and Extractive Evidence Architecture

## Status
Accepted

## Context
Topic research must present findings that are verifiably supported by original web sources. Generative LLM summarization often introduces hallucinations, requires external paid API keys, and complicates factual verification. Furthermore, search snippets returned by search engines are often brief and unverified compared to the full text fetched by WebSift engines.

## Decision
We implement a deterministic, extractive evidence and citation system:
1. **Extractive Paragraph Ranking:** Extract discrete paragraphs from scraped pages and score them deterministically against topic tokens using BM25/TF-IDF token relevance.
2. **Deterministic Citations:** Assign stable, sequential identifiers (`S1`, `S2`, ...) to scraped sources and attach these IDs directly to extracted evidence passages.
3. **Strict Content Tiers:** Clearly differentiate between:
   - Discovered candidate metadata & search engine snippet.
   - Fully scraped webpage text and extracted artifacts.
   - Attributed evidence passages referencing verified sources.
4. **Interactive Provenance:** Every evidence passage presented in the UI and exports links directly to its source card and the original canonical webpage URL.

## Consequences
- **Positive:** Zero hallucination risk; no external paid LLM dependencies; transparent and verifiable provenance; lightweight and laptop-friendly execution.
- **Negative:** Extracted passages are verbatim excerpts rather than synthesized natural language summaries.

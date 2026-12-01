# Topic Research — Source Attribution & Evidence Specification

## 1. Citation Identification Model

Source attribution is a bedrock requirement of WebSift Topic Research. Every scraped and extracted piece of evidence must be tied to a verified source identifier.

### 1.1 Source Identifiers
- Format: `S1`, `S2`, `S3`, ... ordered sequentially by the provider's discovery rank among selected sources.
- Stability: Once assigned to a candidate within a research job, the identifier remains immutable across database records, API responses, UI tabs, and all 8 export formats.

### 1.2 Citation Reference Syntax
In textual overviews, markdown, text, and PDF reports:
- Single source reference: `[S1]`
- Multi-source agreement: `[S1, S3]`
- Clickable links in UI & HTML: `<a href="#source-s1" class="citation-badge">S1</a>`

## 2. Evidence Passage Extraction Algorithm

To prevent generative hallucinations and keep runtime laptop-friendly:
1. **Paragraph Segmentation:** HTML content is parsed using BeautifulSoup; text is extracted from `<p>`, `<blockquote>`, and semantic `<article>` tags.
2. **Relevance Scoring:**
   - Evaluates query term frequency, bi-gram matches, and BM25/TF-IDF token overlap against the research topic.
   - Normalizes score between 0.0 and 1.0.
   - Discards boilerplate paragraphs (length < 30 characters or score < 0.15).
3. **Deduplication:**
   - Jaccard similarity threshold (0.75) between extracted candidate sentences to prune redundant excerpts across sources.
4. **Context Preservation:**
   - Captures parent section heading (closest preceding `<h1>`-`<h6>`), paragraph index within document, and character offset.

## 3. Strict Distinctions

WebSift explicitly enforces three distinct content tiers:
1. **Discovered Candidate Snippet:** Short summary provided by SearXNG/Brave API. Marked as `search_snippet`. NEVER claimed to be verified webpage content.
2. **Scraped & Extracted Content:** Verified full text, headings, tables, and images extracted directly by WebSift's engines from the live destination.
3. **Evidence Passages:** High-relevance excerpts extracted from tier 2 and attributed with `[S#]`.

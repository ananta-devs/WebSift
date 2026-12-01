# Topic Research — Implementation Plan

## 1. Execution Roadmap

- **Phase 0: Inspection, Research & Documentation** (Completed)
  - Inspect codebase, establish specifications, create ADRs and schema definitions.
- **Phase 1: Search Provider Integration**
  - SearchProvider interface, SearXNG adapter, Brave adapter, Mock adapter, query validation.
- **Phase 2: Search Discovery & Source Validation**
  - Candidate normalization, deduplication, SSRF destination validation, domain diversity selection.
- **Phase 3: Research Scraping Pipeline**
  - Multi-source bounded scraping orchestration reusing static and browser engines, robots.txt enforcement, partial failure handling.
- **Phase 4: Evidence Extraction & Citations**
  - Paragraph scoring, deterministic relevance ranking, stable citation IDs (`S1`, `S2`), evidence passage persistence.
- **Phase 5: Research Database & APIs**
  - Research models, database tables, CRUD endpoints, SSE live progress events, deletion and TTL cleanup.
- **Phase 6: Frontend Topic Research Experience**
  - Workflow switch, query hero, SSE progress component, research results dashboard (Overview, Findings, Sources, Search Results, References).
- **Phase 7: Research Export System**
  - JSON, CSV, XLSX, PDF, TXT, Markdown, HTML, ZIP exports preserving citation links.
- **Phase 8: Integration, Security & Performance Hardening**
  - End-to-end integration tests, SSRF edge cases, timeout resilience, laptop memory optimization.
- **Phase 9: Final Comprehensive Audit & Release**
  - Release report generation, documentation sync, final verification run.

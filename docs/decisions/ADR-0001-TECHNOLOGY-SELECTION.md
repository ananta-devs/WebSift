# ADR-0001: Technology Selection for WebSift

## Status
Accepted

## Context
WebSift is a hybrid URL-based web scraping platform requiring high-fidelity extraction from both static and JavaScript-rendered websites. It demands rapid, asynchronous HTTP handling, a headless browser runtime, strict network security controls, and a developer-grade interactive user interface.

## Decision
We select the following core technologies:
1. **Frontend:**
   - **Next.js (App Router) + React + TypeScript:** For a modern, type-safe, component-driven UI with efficient client state, server components where appropriate, and fast bundling.
   - **Tailwind CSS & shadcn/ui Design Principles:** Provides a streamlined design system adhering to developer productivity aesthetics with native light/dark theme support.
   - **Lucide React:** Consistent, lightweight SVG iconography.
2. **Backend:**
   - **Python 3.12+ / FastAPI:** High-performance async ASGI framework with built-in Pydantic v2 validation and automatic OpenAPI documentation.
   - **HTTPX:** Modern async HTTP client supporting streaming responses and custom transport extensions for IP pinning.
   - **BeautifulSoup4 + lxml:** High-speed, robust HTML and XML parsing with tolerant handling of malformed DOMs.
   - **Playwright (Chromium):** Leading modern browser automation tool offering superior isolated context lifecycle, strict request routing, and lower overhead than legacy Selenium.
   - **SQLAlchemy 2.0 + SQLite:** Relational ORM providing asynchronous/synchronous support and zero-config local storage with a seamless migration path to PostgreSQL.
3. **Exporters:**
   - `openpyxl` for multi-tab Microsoft Excel workbooks.
   - Standard Python libraries (`json`, `csv`, `zipfile`) with custom formula injection sanitization.
   - ReportLab / Playwright PDF generation for clean document summaries.

## Consequences
- **Positive:** No commercial or paid API dependencies; reproducible local setup; robust security controls at both network and browser levels; high extraction fidelity across diverse web pages.
- **Negative:** Headless Chromium requires installation of browser binaries (`playwright install chromium`) and approximately 200MB disk space.

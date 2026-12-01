from bs4 import BeautifulSoup

from app.engine.base import RawFetchResult
from app.engine.browser import BrowserEngine
from app.engine.static import StaticEngine


class ScrapingEngineRouter:
    """
    Intelligently routes scraping jobs between StaticEngine and BrowserEngine
    based on requested mode and SPA detection heuristics.
    """

    def __init__(self):
        self.static_engine = StaticEngine()
        self.browser_engine = BrowserEngine()

    def is_likely_spa(self, html_content: str) -> tuple[bool, str]:
        """
        Heuristic evaluation of whether HTML content is a client-rendered Single Page Application.
        """
        if not html_content or len(html_content.strip()) < 100:
            return True, "Initial HTML response is nearly empty."

        soup = BeautifulSoup(html_content, "html.parser")

        # 1. Check for noscript messages
        noscript_tags = soup.find_all("noscript")
        for ns in noscript_tags:
            text = ns.get_text().lower()
            if "javascript" in text and ("enable" in text or "require" in text or "need" in text):
                return True, "Page explicitly requires JavaScript via <noscript>."

        # 2. Check for empty SPA root mount elements
        root_elements = soup.find_all(id=lambda val: val and val.lower() in ("root", "app", "__next", "main-app"))
        for elem in root_elements:
            inner_text = elem.get_text(strip=True)
            if len(inner_text) < 50:
                return True, f"Detected unpopulated SPA mount point <div id='{elem.get('id')}'>."

        # 3. Check text vs script ratio
        body = soup.find("body")
        if body:
            # Strip scripts and styles to measure actual readable text
            text_len = len(body.get_text(strip=True))
            scripts = soup.find_all("script")
            if text_len < 200 and len(scripts) >= 2:
                return True, f"Very low readable text ({text_len} chars) with {len(scripts)} scripts present."

        return False, ""

    async def fetch(self, target_url: str, mode: str = "auto", progress_callback=None) -> RawFetchResult:
        normalized_mode = mode.lower()

        if normalized_mode == "static":
            if progress_callback:
                await progress_callback("FETCHING_PAGE", "Fetching page using Static HTTP engine...")
            return await self.static_engine.fetch(target_url)

        elif normalized_mode == "playwright":
            if progress_callback:
                await progress_callback("RENDERING_PAGE", "Rendering page with headless Chromium engine...")
            return await self.browser_engine.fetch(target_url)

        else:  # Automatic mode
            if progress_callback:
                await progress_callback("FETCHING_PAGE", "Attempting fast static fetch...")

            static_result = await self.static_engine.fetch(target_url)

            # Evaluate heuristics
            needs_js, reason = self.is_likely_spa(static_result.html_content)

            if needs_js:
                if progress_callback:
                    await progress_callback(
                        "RENDERING_PAGE", f"SPA detected ({reason}). Upgrading to headless Chromium rendering..."
                    )

                try:
                    js_result = await self.browser_engine.fetch(target_url)
                    js_result.warnings.append(f"Automatic mode upgraded to JavaScript rendering: {reason}")
                    return js_result
                except Exception as e:
                    # If browser rendering failed unexpectedly, fallback to static result with warning
                    static_result.warnings.append(f"Playwright rendering failed ({e}); falling back to static result.")
                    return static_result

            return static_result


scraping_router = ScrapingEngineRouter()

import asyncio
import logging
import time
from urllib.parse import urlparse

from playwright.async_api import Browser, Playwright, Request, Route, async_playwright

from app.config import settings
from app.engine.base import RawFetchResult
from app.security.proxy import EgressProxyServer
from app.security.ssrf import SSRFSecurityError, resolve_and_validate_destination, validate_and_normalize_url

logger = logging.getLogger(__name__)


class BrowserEngine:
    """
    Engine B: Headless Chromium engine with DNS-aware outbound forward proxy isolation,
    subresource SSRF route interception, isolated ephemeral contexts, and resource usage caps.
    """

    _playwright: Playwright | None = None
    _browser: Browser | None = None
    _proxy_server: EgressProxyServer | None = None
    _proxy_url: str | None = None
    _proxy_loop: asyncio.AbstractEventLoop | None = None
    _browser_loop: asyncio.AbstractEventLoop | None = None
    _lock = asyncio.Lock()
    _semaphore = asyncio.Semaphore(settings.BROWSER_CONCURRENCY)

    @classmethod
    async def get_proxy_server(cls) -> EgressProxyServer | None:
        if not settings.ENABLE_BROWSER_EGRESS_PROXY:
            return None
        current_loop = asyncio.get_running_loop()
        if (
            cls._proxy_server is None
            or not cls._proxy_server._running
            or cls._proxy_loop != current_loop
        ):
            if cls._proxy_server:
                try:
                    await cls._proxy_server.stop()
                except Exception:
                    pass
                cls._proxy_server = None

            try:
                proxy = EgressProxyServer(
                    host=settings.EGRESS_PROXY_HOST,
                    port=settings.EGRESS_PROXY_PORT,
                )
                await proxy.start()
                cls._proxy_server = proxy
                cls._proxy_url = proxy.proxy_url
                cls._proxy_loop = current_loop
            except Exception as e:
                logger.error(f"Failed to start DNS egress proxy for Chromium: {e}")
                raise RuntimeError(
                    f"Browser network isolation failed: Egress proxy could not be started ({e}). "
                    "JavaScript rendering is disabled to preserve network isolation boundaries."
                ) from e
        return cls._proxy_server

    @classmethod
    async def get_browser(cls) -> Browser:
        current_loop = asyncio.get_running_loop()
        async with cls._lock:
            proxy_server = await cls.get_proxy_server()
            proxy_url = proxy_server.proxy_url if proxy_server else None
            proxy_config = {"server": proxy_url} if proxy_url else None

            launch_args = [
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-extensions",
                "--disable-direct-sockets",
                "--disable-features=WebRtcHideLocalIpsWithMdns",
                "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
            ]
            if proxy_url:
                launch_args.extend([
                    f"--proxy-server={proxy_url}",
                    "--proxy-bypass-list=<-loopback>",
                ])

            needs_new_browser = (
                cls._browser_loop != current_loop
                or cls._browser is None
                or not cls._browser.is_connected()
                or cls._playwright is None
                or cls._proxy_url != proxy_url
            )

            if needs_new_browser:
                if cls._browser:
                    try:
                        await cls._browser.close()
                    except Exception:
                        pass
                    cls._browser = None
                if cls._playwright:
                    try:
                        await cls._playwright.stop()
                    except Exception:
                        pass
                    cls._playwright = None

                cls._browser_loop = current_loop
                cls._proxy_url = proxy_url
                cls._playwright = await async_playwright().start()
                cls._browser = await cls._playwright.chromium.launch(
                    headless=True,
                    proxy=proxy_config,
                    args=launch_args,
                )

            return cls._browser

    @classmethod
    async def shutdown(cls):
        async with cls._lock:
            if cls._browser:
                try:
                    await cls._browser.close()
                except Exception:
                    pass
                cls._browser = None
            if cls._playwright:
                try:
                    await cls._playwright.stop()
                except Exception:
                    pass
                cls._playwright = None
            if cls._proxy_server:
                try:
                    await cls._proxy_server.stop()
                except Exception:
                    pass
                cls._proxy_server = None
            cls._browser_loop = None
            cls._proxy_loop = None
            cls._proxy_url = None

    async def fetch(self, target_url: str) -> RawFetchResult:
        validated_url = validate_and_normalize_url(target_url)
        warnings = []
        start_time = time.perf_counter()

        async with self._semaphore:
            browser = await self.get_browser()
            proxy_server = await self.get_proxy_server()
            proxy_config = {"server": proxy_server.proxy_url} if proxy_server else None

            context = await browser.new_context(
                user_agent=settings.USER_AGENT,
                viewport={"width": 1280, "height": 800},
                ignore_https_errors=False,
                java_script_enabled=True,
                proxy=proxy_config,
            )

            try:
                page = await context.new_page()

                # Subresource SSRF and Bandwidth Route Interceptor (Defense-in-depth)
                async def route_interceptor(route: Route, request: Request):
                    req_url = request.url
                    resource_type = request.resource_type

                    # Drop heavy binary media & fonts
                    if resource_type in ("image", "media", "font", "websocket"):
                        await route.abort()
                        return

                    # SSRF subresource check
                    try:
                        parsed = urlparse(req_url)
                        if parsed.scheme.lower() not in ("http", "https"):
                            await route.abort()
                            return

                        hostname = parsed.hostname
                        if hostname:
                            port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
                            from app.security.proxy import is_port_allowed
                            allowed, reason = is_port_allowed(port)
                            if not allowed:
                                logger.debug(f"Subresource blocked by port policy: {req_url} ({reason})")
                                await route.abort()
                                return
                            resolve_and_validate_destination(hostname, port)
                    except (SSRFSecurityError, Exception):
                        await route.abort()
                        return

                    await route.continue_()

                await page.route("**/*", route_interceptor)

                # Navigation
                nav_timeout_ms = settings.BROWSER_TIMEOUT_SECONDS * 1000
                response = await page.goto(
                    validated_url,
                    wait_until="domcontentloaded",
                    timeout=nav_timeout_ms,
                )

                # Brief wait for client hydration to settle
                try:
                    await page.wait_for_load_state("networkidle", timeout=3000)
                except Exception:
                    # Non-fatal if page keeps open long-polling or SSE
                    pass

                # Collect full redirect chain from Playwright request history
                redirect_chain = []
                req_hop = response.request if response else None
                while req_hop:
                    redirect_chain.insert(0, req_hop.url)
                    req_hop = req_hop.redirected_from
                if not redirect_chain:
                    redirect_chain = [validated_url]

                final_url = page.url
                status_code = response.status if response else 200
                headers = dict(response.headers) if response else {}
                content_type = headers.get("content-type", "text/html")

                rendered_html = await page.content()
                duration = time.perf_counter() - start_time

                return RawFetchResult(
                    requested_url=target_url,
                    final_url=final_url,
                    status_code=status_code,
                    headers=headers,
                    content_type=content_type,
                    encoding="utf-8",
                    html_content=rendered_html,
                    duration_seconds=round(duration, 3),
                    engine_used="playwright",
                    redirect_chain=redirect_chain,
                    warnings=warnings,
                )

            except Exception as e:
                # Wrap Playwright errors cleanly
                error_msg = str(e)
                if "Timeout" in error_msg:
                    raise TimeoutError(
                        f"Headless browser timed out after {settings.BROWSER_TIMEOUT_SECONDS}s while rendering {validated_url}"
                    )
                raise RuntimeError(f"Browser rendering failed: {error_msg}")
            finally:
                await context.close()

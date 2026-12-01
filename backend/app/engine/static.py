import time
from urllib.parse import urljoin

import httpx

from app.config import settings
from app.engine.base import RawFetchResult
from app.security.ssrf import SSRFSecurityError, validate_and_normalize_url
from app.security.transport import PinnedIPAsyncTransport


class StaticEngine:
    """
    Engine A: High-speed asynchronous static HTTP fetcher with pinned IP transport,
    strict redirect inspection, and body size limits.
    """

    def __init__(self):
        self.transport = PinnedIPAsyncTransport()

    async def fetch(self, target_url: str) -> RawFetchResult:
        current_url = validate_and_normalize_url(target_url)
        redirect_chain = [current_url]
        warnings = []

        start_time = time.perf_counter()
        max_bytes = settings.MAX_BODY_SIZE_MB * 1024 * 1024
        hops = 0

        async with httpx.AsyncClient(
            transport=self.transport,
            timeout=settings.REQUEST_TIMEOUT_SECONDS,
            headers={
                "User-Agent": settings.USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
            follow_redirects=False,
        ) as client:
            while True:
                response = await client.get(current_url)
                status = response.status_code

                # Redirect handling
                if status in (301, 302, 303, 307, 308):
                    hops += 1
                    if hops > settings.MAX_REDIRECT_HOPS:
                        raise SSRFSecurityError(
                            f"Redirect limit exceeded (maximum {settings.MAX_REDIRECT_HOPS} hops allowed)."
                        )

                    location = response.headers.get("location")
                    if not location:
                        raise SSRFSecurityError(f"HTTP {status} redirect received without Location header.")

                    # Resolve relative redirect against current URL
                    next_url = urljoin(current_url, location)
                    # Validate next URL against SSRF policy
                    next_url = validate_and_normalize_url(next_url)

                    if next_url in redirect_chain:
                        raise SSRFSecurityError(f"Circular redirect detected targeting {next_url}")

                    redirect_chain.append(next_url)
                    current_url = next_url
                    continue
                else:
                    break

            # Response received
            content_type_header = response.headers.get("content-type", "")
            content_type = content_type_header.split(";")[0].strip().lower() if content_type_header else "text/html"

            # Check supported content types
            if content_type and not (
                "text" in content_type or "html" in content_type or "xml" in content_type or "json" in content_type
            ):
                warnings.append(
                    f"Response Content-Type '{content_type}' is not typical HTML. Parsing may produce limited results."
                )

            # Check Content-Length header first if available
            cl_header = response.headers.get("content-length")
            if cl_header:
                try:
                    if int(cl_header) > max_bytes:
                        raise SSRFSecurityError(
                            f"Response Content-Length {cl_header} bytes exceeds configured limit of {max_bytes} bytes."
                        )
                except ValueError:
                    pass

            # Read content with size guard
            raw_body = response.content
            if len(raw_body) > max_bytes:
                raise SSRFSecurityError(
                    f"Response size {len(raw_body)} bytes exceeds configured limit of {max_bytes} bytes."
                )

            # Decode content
            encoding = response.encoding or "utf-8"
            try:
                html_text = raw_body.decode(encoding, errors="replace")
            except Exception:
                html_text = raw_body.decode("utf-8", errors="replace")

            duration = time.perf_counter() - start_time

            return RawFetchResult(
                requested_url=target_url,
                final_url=current_url,
                status_code=status,
                headers=dict(response.headers),
                content_type=content_type_header,
                encoding=encoding,
                html_content=html_text,
                duration_seconds=round(duration, 3),
                engine_used="static",
                redirect_chain=redirect_chain,
                warnings=warnings,
            )

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Literal
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.config import settings
from app.security.ssrf import SSRFSecurityError, validate_and_normalize_url
from app.security.transport import PinnedIPAsyncTransport

RobotsDecision = Literal["allowed", "disallowed", "missing", "error"]


class RobotsDisallowedError(Exception):
    """Raised when crawling is halted by target robots.txt policy."""

    pass


class RobotsChecker:
    """
    RFC 9309 compliant robots.txt evaluator with in-memory TTL caching
    and SSRF-guarded network fetching.
    """

    def __init__(self, cache_ttl_seconds: int = 3600):
        self.cache_ttl = timedelta(seconds=cache_ttl_seconds)
        # Cache keyed by origin: (parser, expiry_datetime, decision_if_failed)
        self._cache: dict[str, tuple[RobotFileParser | None, datetime, RobotsDecision]] = {}
        self._lock = asyncio.Lock()

    def _get_origin(self, parsed_url) -> str:
        port_part = f":{parsed_url.port}" if parsed_url.port and parsed_url.port not in (80, 443) else ""
        return f"{parsed_url.scheme.lower()}://{parsed_url.hostname.lower()}{port_part}"

    async def check_url_allowed(self, target_url: str) -> tuple[bool, RobotsDecision, str]:
        """
        Determines whether target_url can be crawled under RFC 9309.
        Returns: (is_allowed, decision_type, explanation_message)
        """
        try:
            norm_url = validate_and_normalize_url(target_url)
            parsed = urlparse(norm_url)
            origin = self._get_origin(parsed)
            robots_url = urljoin(origin, "/robots.txt")
        except SSRFSecurityError as e:
            return False, "disallowed", f"Blocked destination: {e}"
        except Exception as e:
            return False, "error", f"URL parsing error: {e}"

        now = datetime.now(UTC)

        async with self._lock:
            cached_entry = self._cache.get(origin)
            if cached_entry and cached_entry[1] > now:
                parser, _, cached_decision = cached_entry
                if parser is None:
                    # When robots was missing or 404, default is allowed
                    if cached_decision == "missing":
                        return True, "missing", "robots.txt not found (404/missing); crawling allowed."
                    return True, "error", "robots.txt unreachable; defaulting to allowed per RFC 9309."
                allowed = parser.can_fetch(settings.USER_AGENT, norm_url)
                decision: RobotsDecision = "allowed" if allowed else "disallowed"
                msg = f"Policy evaluated from cached rules: {decision}"
                return allowed, decision, msg

        # Fetch robots.txt via PinnedIPAsyncTransport
        transport = PinnedIPAsyncTransport()
        try:
            async with httpx.AsyncClient(
                transport=transport,
                timeout=10.0,
                headers={"User-Agent": settings.USER_AGENT},
                follow_redirects=True,
            ) as client:
                resp = await client.get(robots_url)
                status = resp.status_code

                if status == 200:
                    text_content = resp.text
                    parser = RobotFileParser()
                    parser.parse(text_content.splitlines())
                    allowed = parser.can_fetch(settings.USER_AGENT, norm_url)
                    decision = "allowed" if allowed else "disallowed"

                    async with self._lock:
                        self._cache[origin] = (parser, now + self.cache_ttl, decision)

                    msg = "robots.txt parsed; action permitted." if allowed else "Target path disallowed by robots.txt."
                    return allowed, decision, msg

                elif 400 <= status < 500:
                    # RFC 9309: A 4xx status (notably 404) means no restrictions
                    async with self._lock:
                        self._cache[origin] = (None, now + self.cache_ttl, "missing")
                    return True, "missing", f"robots.txt returned HTTP {status}; full crawl permitted."

                else:
                    # 5xx or server errors: RFC 9309 recommends considering temporarily unavailable
                    async with self._lock:
                        self._cache[origin] = (None, now + timedelta(minutes=15), "error")
                    return True, "error", f"robots.txt returned HTTP {status}; proceed with caution."

        except Exception as e:
            # Network failure fetching robots.txt: treat as unreachable, allow crawl with warning
            async with self._lock:
                self._cache[origin] = (None, now + timedelta(minutes=10), "error")
            return True, "error", f"Failed to fetch robots.txt ({e}); crawling allowed per RFC 9309 unreachable rules."


robots_checker = RobotsChecker()

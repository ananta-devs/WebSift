import ipaddress
import math
import time
from collections import defaultdict
from typing import ClassVar

from fastapi import HTTPException, Request, status

from app.config import settings


class IPRateLimiter:
    """
    In-memory sliding-window IP rate limiter with trusted proxy validation,
    endpoint-specific quotas, concurrent job tracking, and Retry-After header generation.
    """

    _requests: ClassVar[dict[str, list[float]]] = defaultdict(list)
    _active_jobs: ClassVar[dict[str, int]] = defaultdict(int)
    _active_domains: ClassVar[dict[str, int]] = defaultdict(int)

    @classmethod
    def is_trusted_proxy(cls, host: str) -> bool:
        """
        Determines if a direct socket connection originates from a trusted reverse proxy.
        Supports exact IP matching, CIDR subnets (e.g. 172.16.0.0/12), and explicit hostnames.
        """
        if not host:
            return False

        trusted_list = (
            [settings.TRUSTED_PROXIES]
            if isinstance(settings.TRUSTED_PROXIES, str)
            else settings.TRUSTED_PROXIES
        )

        if host in trusted_list:
            return True

        try:
            direct_ip = ipaddress.ip_address(host)
            for trusted in trusted_list:
                try:
                    if "/" in trusted:
                        if direct_ip in ipaddress.ip_network(trusted, strict=False):
                            return True
                    elif direct_ip == ipaddress.ip_address(trusted):
                        return True
                except ValueError:
                    if host == trusted:
                        return True
        except ValueError:
            pass

        return False

    @classmethod
    def get_client_ip(cls, request: Request) -> str:
        """
        Extracts the real client IP.
        Only trusts X-Forwarded-For or X-Real-IP if request.client.host is verified
        against TRUSTED_PROXIES (including CIDR ranges).
        """
        direct_host = request.client.host if request.client else "127.0.0.1"

        # Check if direct connection is from a trusted reverse proxy
        is_trusted = cls.is_trusted_proxy(direct_host)

        if is_trusted:
            # Check X-Real-IP first (overwritten by reverse proxy like Caddy)
            real_ip = request.headers.get("X-Real-IP")
            if real_ip:
                real_ip_clean = real_ip.strip()
                try:
                    ipaddress.ip_address(real_ip_clean)
                    return real_ip_clean
                except ValueError:
                    pass

            # Check X-Forwarded-For
            forwarded = request.headers.get("X-Forwarded-For")
            if forwarded:
                # First address in list is original client
                client_part = forwarded.split(",")[0].strip()
                try:
                    ipaddress.ip_address(client_part)
                    return client_part
                except ValueError:
                    pass

        # If direct connection is untrusted or headers are invalid, ignore forwarding headers
        return direct_host

    @classmethod
    def check_rate_limit(
        cls,
        request: Request,
        action: str,
        limit_per_minute: int,
        window_seconds: float = 60.0,
    ):
        """Enforces sliding-window rate limit for a client IP."""
        if not settings.RATE_LIMIT_ENABLED:
            return

        client_ip = cls.get_client_ip(request)
        key = f"{client_ip}:{action}"
        now = time.monotonic()

        # Prune older than window
        timestamps = cls._requests[key]
        cutoff = now - window_seconds
        while timestamps and timestamps[0] < cutoff:
            timestamps.pop(0)

        if len(timestamps) >= limit_per_minute:
            retry_after = max(1, math.ceil(timestamps[0] + window_seconds - now))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {action}. Try again in {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )

        timestamps.append(now)

        # Periodic prune of stale keys to avoid unbounded memory growth
        if len(cls._requests) > 1000:
            stale_keys = [k for k, v in cls._requests.items() if not v or v[-1] < cutoff]
            for sk in stale_keys:
                del cls._requests[sk]

    @classmethod
    def acquire_job_slot_by_ip(cls, client_ip: str, domain: str | None = None):
        """Validates that client concurrent job limits and domain concurrency limits are not exceeded."""
        if not settings.RATE_LIMIT_ENABLED:
            return

        # Check client IP concurrent limit
        current_active = cls._active_jobs[client_ip]
        if current_active >= settings.MAX_CONCURRENT_JOBS:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Maximum concurrent jobs ({settings.MAX_CONCURRENT_JOBS}) reached for this client.",
                headers={"Retry-After": "5"},
            )

        # Check domain concurrency limit
        if domain:
            domain_clean = domain.lower().split(":")[0]
            current_domain_active = cls._active_domains[domain_clean]
            if current_domain_active >= settings.MAX_CONCURRENT_PER_DOMAIN:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Maximum concurrent jobs ({settings.MAX_CONCURRENT_PER_DOMAIN}) reached for domain '{domain_clean}'.",
                    headers={"Retry-After": "5"},
                )

        cls._active_jobs[client_ip] += 1
        if domain:
            cls._active_domains[domain.lower().split(":")[0]] += 1

    @classmethod
    def acquire_job_slot(cls, request: Request, domain: str | None = None):
        """Validates that concurrent job limits are not exceeded."""
        client_ip = cls.get_client_ip(request)
        cls.acquire_job_slot_by_ip(client_ip, domain)

    @classmethod
    def release_job_slot(cls, client_ip: str, domain: str | None = None):
        """Releases an active job slot."""
        if client_ip in cls._active_jobs and cls._active_jobs[client_ip] > 0:
            cls._active_jobs[client_ip] -= 1
        if domain:
            d_clean = domain.lower().split(":")[0]
            if d_clean in cls._active_domains and cls._active_domains[d_clean] > 0:
                cls._active_domains[d_clean] -= 1

    @classmethod
    def reset(cls):
        """Resets all tracking counters (used in testing)."""
        cls._requests.clear()
        cls._active_jobs.clear()
        cls._active_domains.clear()


# FastAPI Dependency functions
async def check_general_rate_limit(request: Request):
    IPRateLimiter.check_rate_limit(
        request,
        action="general",
        limit_per_minute=settings.RATE_LIMIT_PER_MINUTE,
    )


async def check_job_creation_rate_limit(request: Request):
    IPRateLimiter.check_rate_limit(
        request,
        action="job_creation",
        limit_per_minute=settings.RATE_LIMIT_JOB_CREATION_PER_MINUTE,
    )


async def check_export_rate_limit(request: Request):
    IPRateLimiter.check_rate_limit(
        request,
        action="export",
        limit_per_minute=settings.RATE_LIMIT_EXPORT_PER_MINUTE,
    )

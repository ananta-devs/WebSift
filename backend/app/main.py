import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.jobs import router as jobs_router
from app.api.v1.research import router as research_router
from app.config import settings
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.engine.browser import BrowserEngine
from app.research.service import research_service
from app.security.rate_limiter import IPRateLimiter
from app.services.job_service import job_service


async def periodic_cleanup():
    """Background task to periodically purge expired completed/failed scraping and research records."""
    while True:
        try:
            await asyncio.sleep(3600)  # Clean every hour
            with SessionLocal() as db:
                count_scrape = job_service.purge_expired(db)
                count_research = research_service.purge_expired(db)
                total = count_scrape + count_research
                if total > 0:
                    print(f"[Cleanup] Purged {count_scrape} scraping jobs and {count_research} research jobs.")
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"[Cleanup Error] {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize database schema & recover interrupted jobs
    init_db()
    with SessionLocal() as db:
        job_service.recover_interrupted_jobs(db)
        research_service.recover_interrupted_jobs(db)

    # Start bounded worker pools
    await job_service.start_workers()
    await research_service.start_workers()

    cleanup_task = asyncio.create_task(periodic_cleanup())
    yield

    # Shutdown: Stop cleanup task, gracefully drain workers & shutdown browser
    cleanup_task.cancel()
    await job_service.shutdown()
    await research_service.shutdown()
    await BrowserEngine.shutdown()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Production-grade URL-based Web Scraping and Topic Research Platform API",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Enforces per-client IP sliding window rate limits on inbound HTTP traffic."""
    path = request.url.path
    if path not in ("/health", "/api/health", f"{settings.API_V1_PREFIX}/health"):
        try:
            IPRateLimiter.check_rate_limit(
                request,
                action="general",
                limit_per_minute=settings.RATE_LIMIT_PER_MINUTE,
            )
        except HTTPException as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail},
                headers=e.headers,
            )
    return await call_next(request)


# Mount Routes
app.include_router(jobs_router, prefix=settings.API_V1_PREFIX)
app.include_router(research_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
@app.get(f"{settings.API_V1_PREFIX}/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
    }

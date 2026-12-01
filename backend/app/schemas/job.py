from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class JobCreateRequest(BaseModel):
    url: str = Field(..., description="Target webpage URL to scrape (HTTP/HTTPS)")
    mode: Literal["auto", "static", "playwright"] = Field("auto", description="Scraping mode")


class JobEventResponse(BaseModel):
    stage: str
    message: str
    timestamp: datetime

    class Config:
        from_attributes = True


class JobResponse(BaseModel):
    id: str
    url: str
    mode: str
    status: str
    http_status: int | None = None
    duration_ms: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    expires_at: datetime

    class Config:
        from_attributes = True


class JobDetailResponse(JobResponse):
    events: list[JobEventResponse] = []

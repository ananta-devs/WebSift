import json
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_DEFAULT_DB_FILE = _BACKEND_DIR / "websift.db"
_DEFAULT_EXPORT_DIR = _BACKEND_DIR / "tmp" / "exports"


class Settings(BaseSettings):
    # App Information
    PROJECT_NAME: str = "WebSift"
    VERSION: str = "1.3.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # Server Binding
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    WORKERS: int = 1

    # Storage & Database
    DB_URL: str = f"sqlite:///{_DEFAULT_DB_FILE.as_posix()}"
    EXPORT_DIR: str = str(_DEFAULT_EXPORT_DIR)
    SQLITE_BUSY_TIMEOUT_MS: int = 10000

    # Topic Research Configuration (v1.3.0)
    SEARCH_PROVIDER: str = Field(
        default="searxng",
        validation_alias=AliasChoices("WEBSIFT_SEARCH_PROVIDER", "SEARCH_PROVIDER"),
    )
    SEARXNG_BASE_URL: str = Field(
        default="http://searxng:8080",
        validation_alias=AliasChoices("WEBSIFT_SEARXNG_BASE_URL", "SEARXNG_BASE_URL"),
    )
    BRAVE_SEARCH_API_KEY: str | None = Field(
        default=None,
        validation_alias=AliasChoices("WEBSIFT_BRAVE_SEARCH_API_KEY", "BRAVE_SEARCH_API_KEY"),
    )
    RESEARCH_DEFAULT_SOURCE_LIMIT: int = 8
    RESEARCH_MAX_SOURCE_LIMIT: int = 12
    RESEARCH_CANDIDATE_LIMIT: int = 20
    RESEARCH_STATIC_CONCURRENCY: int = 2
    RESEARCH_CACHE_TTL_MINUTES: int = 15

    # Scraping Configuration
    MAX_CONCURRENT_JOBS: int = 5
    MAX_CONCURRENT_PER_DOMAIN: int = 5
    BROWSER_CONCURRENCY: int = 1
    JOB_TTL_HOURS: int = 24
    MAX_BODY_SIZE_MB: int = 10
    REQUEST_TIMEOUT_SECONDS: int = 20
    BROWSER_TIMEOUT_SECONDS: int = 20
    MAX_REDIRECT_HOPS: int = 5

    # Outbound Egress Network Security (Phase 1)
    ENABLE_BROWSER_EGRESS_PROXY: bool = True
    EGRESS_PROXY_HOST: str = "127.0.0.1"
    EGRESS_PROXY_PORT: int = 0
    ALLOWED_OUTBOUND_PORTS: list[int] | str = [80, 443]

    # Rate Limiting (Phase 2)
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 20
    RATE_LIMIT_JOB_CREATION_PER_MINUTE: int = 20
    RATE_LIMIT_EXPORT_PER_MINUTE: int = 30
    TRUSTED_PROXIES: list[str] | str = [
        "127.0.0.1",
        "::1",
        "172.16.0.0/12",
        "172.17.0.0/16",
        "172.18.0.0/16",
        "172.19.0.0/16",
        "10.0.0.0/8",
    ]

    # Bounded Queue & Lifecycle (Phase 5)
    MAX_QUEUE_SIZE: int = 50
    MAX_CONCURRENT_WORKERS: int = 3
    GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS: int = 10

    # User Agent
    USER_AGENT: str = "WebSiftBot/1.0 (+https://github.com/websift; web scraping platform)"

    # CORS
    ALLOW_ORIGINS: list[str] | str = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @field_validator("TRUSTED_PROXIES", "ALLOW_ORIGINS", mode="after")
    @classmethod
    def parse_str_list(cls, v: list[str] | str) -> list[str]:
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

    @field_validator("ALLOWED_OUTBOUND_PORTS", mode="after")
    @classmethod
    def parse_int_list(cls, v: list[int] | str) -> list[int]:
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                try:
                    return [int(x) for x in json.loads(v)]
                except Exception:
                    pass
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v

    class Config:
        env_prefix = "WEBSIFT_"
        env_file = ".env"
        extra = "ignore"


settings = Settings()

# Ensure database directory and export directory exist
if settings.DB_URL.startswith("sqlite:///"):
    try:
        db_path = settings.DB_URL.replace("sqlite:///", "")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

Path(settings.EXPORT_DIR).mkdir(parents=True, exist_ok=True)

from dataclasses import dataclass, field


@dataclass
class RawFetchResult:
    requested_url: str
    final_url: str
    status_code: int
    headers: dict[str, str] = field(default_factory=dict)
    content_type: str = "text/html"
    encoding: str = "utf-8"
    html_content: str = ""
    duration_seconds: float = 0.0
    engine_used: str = "static"
    redirect_chain: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

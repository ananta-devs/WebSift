import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.schemas.result import ImageItem


class ImagesExtractor:
    """Extracts image elements, resolves URLs, and parses responsive srcset candidates."""

    @staticmethod
    def _parse_dimension(val: str | None) -> int | None:
        if not val:
            return None
        match = re.search(r"\d+", str(val))
        return int(match.group(0)) if match else None

    @staticmethod
    def extract(soup: BeautifulSoup, base_url: str) -> list[ImageItem]:
        images: list[ImageItem] = []
        base_tag = soup.find("base", href=True)
        effective_base = urljoin(base_url, base_tag["href"].strip()) if base_tag else base_url

        img_tags = soup.find_all("img")

        for idx, img in enumerate(img_tags, start=1):
            src = img.get("src") or img.get("data-src") or ""
            src_clean = src.strip()
            if not src_clean:
                continue

            try:
                resolved_url = urljoin(effective_base, src_clean)
            except Exception:
                resolved_url = src_clean

            alt = img.get("alt", "").strip()
            title = img.get("title", "").strip()
            width = ImagesExtractor._parse_dimension(img.get("width"))
            height = ImagesExtractor._parse_dimension(img.get("height"))
            loading = img.get("loading")

            # Parse srcset
            srcset_candidates = []
            srcset_val = img.get("srcset") or img.get("data-srcset")
            if srcset_val:
                for candidate in srcset_val.split(","):
                    parts = candidate.strip().split()
                    if parts:
                        candidate_url = parts[0]
                        try:
                            abs_candidate = urljoin(effective_base, candidate_url)
                            srcset_candidates.append(abs_candidate)
                        except Exception:
                            srcset_candidates.append(candidate_url)

            images.append(
                ImageItem(
                    index=idx,
                    src=src_clean,
                    resolved_url=resolved_url,
                    alt=alt,
                    title=title,
                    width=width,
                    height=height,
                    loading=loading,
                    srcset=srcset_candidates,
                )
            )

        return images

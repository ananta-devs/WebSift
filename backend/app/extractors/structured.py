import json
from typing import Any

from bs4 import BeautifulSoup


class StructuredDataExtractor:
    """Extracts JSON-LD and Schema.org structured metadata blocks."""

    @staticmethod
    def extract(soup: BeautifulSoup) -> list[dict[str, Any]]:
        structured_blocks: list[dict[str, Any]] = []

        json_ld_tags = soup.find_all("script", type=lambda val: val and "application/ld+json" in val.lower())

        for tag in json_ld_tags:
            content = tag.string or tag.get_text()
            if not content:
                continue

            content_clean = content.strip()
            try:
                parsed = json.loads(content_clean)
                if isinstance(parsed, dict):
                    structured_blocks.append(parsed)
                elif isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, dict):
                            structured_blocks.append(item)
            except Exception:
                # Tolerate malformed JSON-LD block without interrupting extraction
                continue

        return structured_blocks

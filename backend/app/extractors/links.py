from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from app.schemas.result import LinkItem


class LinksExtractor:
    """Extracts anchor links, resolves relative URLs, and classifies internal vs external."""

    @staticmethod
    def extract(soup: BeautifulSoup, base_url: str) -> list[LinkItem]:
        links: list[LinkItem] = []
        base_parsed = urlparse(base_url)
        base_domain = base_parsed.netloc.lower()

        # Check for <base href="...">
        base_tag = soup.find("base", href=True)
        effective_base = urljoin(base_url, base_tag["href"].strip()) if base_tag else base_url

        anchor_tags = soup.find_all("a", href=True)

        for idx, a in enumerate(anchor_tags, start=1):
            raw_href = a["href"].strip()
            if not raw_href or raw_href.startswith("#"):
                continue

            # Anchor text: check text or child image alt
            text = a.get_text(separator=" ", strip=True)
            if not text:
                img_child = a.find("img", alt=True)
                if img_child and img_child.get("alt"):
                    text = f"[Image: {img_child['alt'].strip()}]"

            # Resolve absolute URL
            if raw_href.lower().startswith(("javascript:", "mailto:", "tel:", "data:")):
                resolved = raw_href
                is_internal = False
            else:
                try:
                    resolved = urljoin(effective_base, raw_href)
                    resolved_parsed = urlparse(resolved)
                    is_internal = (resolved_parsed.netloc.lower() == base_domain) or (
                        resolved_parsed.netloc.lower().endswith("." + base_domain)
                    )
                except Exception:
                    resolved = raw_href
                    is_internal = False

            # Classify link type
            raw_lower = raw_href.lower()
            if raw_lower.startswith("mailto:"):
                link_type = "mailto"
            elif raw_lower.startswith("tel:"):
                link_type = "tel"
            elif raw_lower.startswith("javascript:"):
                link_type = "javascript"
            elif raw_lower.startswith("#"):
                link_type = "anchor"
            elif is_internal:
                link_type = "internal"
            else:
                link_type = "external"

            # Rel attributes
            rel_attr = a.get("rel", [])
            rel_list = rel_attr if isinstance(rel_attr, list) else [str(rel_attr)]

            target = a.get("target")

            links.append(
                LinkItem(
                    index=idx,
                    href=raw_href,
                    resolved_url=resolved,
                    text=text,
                    is_internal=is_internal,
                    link_type=link_type,
                    rel=rel_list,
                    target=target,
                )
            )

        return links

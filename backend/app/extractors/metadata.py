from bs4 import BeautifulSoup

from app.schemas.result import MetadataBundle


class MetadataExtractor:
    """Extracts standard meta tags, OpenGraph, Twitter Cards, robots, and canonical links."""

    @staticmethod
    def extract(soup: BeautifulSoup) -> MetadataBundle:
        standard = {}
        open_graph = {}
        twitter_card = {}
        robots = None
        canonical = None

        # Canonical link
        canon_tag = soup.find(
            "link",
            rel=lambda val: val and "canonical" in [v.lower() for v in (val if isinstance(val, list) else [val])],
        )
        if canon_tag and canon_tag.get("href"):
            canonical = canon_tag["href"].strip()

        # Meta tags
        meta_tags = soup.find_all("meta")
        for tag in meta_tags:
            name = tag.get("name") or tag.get("property") or tag.get("http-equiv")
            content = tag.get("content")

            if not name or content is None:
                continue

            name_clean = name.strip()
            name_lower = name_clean.lower()
            content_clean = content.strip()

            if name_lower.startswith("og:"):
                open_graph[name_clean] = content_clean
            elif name_lower.startswith("twitter:"):
                twitter_card[name_clean] = content_clean
            elif name_lower == "robots":
                robots = content_clean
                standard[name_clean] = content_clean
            else:
                standard[name_clean] = content_clean

        return MetadataBundle(
            standard=standard,
            open_graph=open_graph,
            twitter_card=twitter_card,
            robots=robots,
            canonical=canonical,
        )

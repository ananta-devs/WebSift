from bs4 import BeautifulSoup

from app.schemas.result import HeadingItem


class HeadingsExtractor:
    """Extracts H1 through H6 headings in sequential document order."""

    @staticmethod
    def extract(soup: BeautifulSoup) -> list[HeadingItem]:
        headings: list[HeadingItem] = []
        heading_tags = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])

        for idx, tag in enumerate(heading_tags, start=1):
            text = tag.get_text(separator=" ", strip=True)
            if not text:
                continue

            level = int(tag.name[1])  # 'h1' -> 1
            headings.append(
                HeadingItem(
                    index=idx,
                    level=level,
                    text=text,
                )
            )

        return headings

import copy
import re

from bs4 import BeautifulSoup

from app.schemas.result import TextExtraction

BOILERPLATE_TAGS = [
    "script",
    "style",
    "noscript",
    "svg",
    "nav",
    "footer",
    "header",
    "aside",
    "iframe",
    "form",
    "button",
    "input",
    "select",
    "textarea",
]


class TextExtractor:
    """Extracts readable textual content, paragraphs, and readability metrics."""

    @staticmethod
    def extract(soup: BeautifulSoup) -> TextExtraction:
        # Create a deep copy to avoid stripping tags from the main soup
        soup_copy = copy.copy(soup)

        for tag in soup_copy.find_all(BOILERPLATE_TAGS):
            tag.decompose()

        # Prioritize main semantic containers if available
        content_container = (
            soup_copy.find("main")
            or soup_copy.find("div", {"role": "main"})
            or soup_copy.find("article")
            or soup_copy.find("body")
            or soup_copy
        )

        # Extract discrete paragraphs
        paragraphs = []
        p_tags = content_container.find_all(["p", "blockquote"])
        for p in p_tags:
            text = p.get_text(separator=" ", strip=True)
            if len(text) > 20:  # Meaningful paragraph threshold
                paragraphs.append(text)

        # Extract discrete list items
        list_items = []
        for li in content_container.find_all("li"):
            li_text = li.get_text(separator=" ", strip=True)
            if li_text and len(li_text) > 3:
                list_items.append(li_text)

        # Extract dedicated article content when <article> tag is present
        article_tag = soup_copy.find("article")
        article_content = article_tag.get_text(separator="\n", strip=True) if article_tag else None

        # Main readable text
        raw_text = content_container.get_text(separator="\n", strip=True)
        # Collapse excessive blank lines
        cleaned_text = re.sub(r"\n{3,}", "\n\n", raw_text)

        words = re.findall(r"\b\w+\b", cleaned_text)
        word_count = len(words)
        char_count = len(cleaned_text)

        return TextExtraction(
            main_text=cleaned_text,
            paragraphs=paragraphs,
            list_items=list_items,
            article_content=article_content,
            word_count=word_count,
            character_count=char_count,
        )

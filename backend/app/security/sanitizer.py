from typing import Any

from bs4 import BeautifulSoup

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

DANGEROUS_TAGS = {
    "script",
    "style",
    "iframe",
    "object",
    "embed",
    "form",
    "input",
    "textarea",
    "button",
    "select",
    "frame",
    "frameset",
    "applet",
    "meta",
    "link",
    "base",
}

SAFE_ATTRIBUTES = {"href", "src", "alt", "title", "class", "id", "name", "width", "height", "target", "rel", "data-*"}


def sanitize_for_spreadsheet(value: Any) -> Any:
    """
    Prevents CSV / Excel Formula Injection (CSV DDE attack).
    Prepends an apostrophe if the value begins with =, +, -, @, \\t, or \\r.
    """
    if isinstance(value, str):
        if value and value[0] in FORMULA_PREFIXES:
            return f"'{value}"
        val_stripped = value.strip()
        if val_stripped and val_stripped[0] in FORMULA_PREFIXES:
            return f"'{value}"
        return value
    return value


def sanitize_html(raw_html: str) -> str:
    """
    Parses and cleans HTML into a safe reader-mode representation by purging
    executable scripts, embeds, forms, and event handler attributes.
    """
    if not raw_html:
        return ""

    soup = BeautifulSoup(raw_html, "html.parser")

    # Prune dangerous tags entirely
    for tag in soup.find_all(DANGEROUS_TAGS):
        tag.decompose()

    # Clean attributes on remaining elements
    for element in soup.find_all(True):
        attrs = dict(element.attrs)
        for attr, val in attrs.items():
            attr_lower = attr.lower()
            # Strip event handlers (onload, onclick, onmouseover, etc.)
            if attr_lower.startswith("on"):
                del element.attrs[attr]
                continue

            # Strip javascript:, vbscript:, and non-image data: URIs in attributes
            if isinstance(val, str):
                val_clean = val.strip().lower()
                if val_clean.startswith(("javascript:", "vbscript:")) or (
                    val_clean.startswith("data:") and not (element.name == "img" and val_clean.startswith("data:image/"))
                ):
                    del element.attrs[attr]
                    continue

            # Check attribute whitelist
            if attr_lower not in SAFE_ATTRIBUTES and not attr_lower.startswith("data-"):
                del element.attrs[attr]

    return str(soup)

from bs4 import BeautifulSoup

from app.schemas.result import TableItem


class TablesExtractor:
    """Extracts structured tables with headers, row matrices, and captions."""

    @staticmethod
    def extract(soup: BeautifulSoup) -> list[TableItem]:
        tables: list[TableItem] = []
        table_tags = soup.find_all("table")

        for idx, table in enumerate(table_tags, start=1):
            caption_tag = table.find("caption")
            caption = caption_tag.get_text(separator=" ", strip=True) if caption_tag else None

            headers: list[str] = []
            rows: list[list[str]] = []

            # Headers extraction
            thead = table.find("thead")
            if thead:
                header_row = thead.find("tr")
                if header_row:
                    headers = [th.get_text(separator=" ", strip=True) for th in header_row.find_all(["th", "td"])]

            # If no thead, check first tr with th elements
            if not headers:
                first_tr = table.find("tr")
                if first_tr:
                    th_elements = first_tr.find_all("th")
                    if th_elements:
                        headers = [th.get_text(separator=" ", strip=True) for th in th_elements]

            # Rows extraction
            tr_elements = table.find_all("tr")
            for tr in tr_elements:
                # If row is inside thead, skip it
                if thead and tr.find_parent("thead") is thead:
                    continue
                # If first row was used as header, skip it
                if not thead and headers and tr is tr_elements[0]:
                    continue

                cells = [td.get_text(separator=" ", strip=True) for td in tr.find_all(["td", "th"])]
                if cells and any(cell for cell in cells):
                    rows.append(cells)

            # Determine column count
            max_cols = max(len(headers), max((len(r) for r in rows), default=0))

            # Normalize row lengths
            for r in rows:
                if len(r) < max_cols:
                    r.extend([""] * (max_cols - len(r)))

            # If no explicit headers were found, generate col 1, col 2...
            if not headers and rows:
                headers = [f"Column {i + 1}" for i in range(max_cols)]

            tables.append(
                TableItem(
                    index=idx,
                    caption=caption,
                    headers=headers,
                    rows=rows,
                    row_count=len(rows),
                    col_count=max_cols,
                )
            )

        return tables

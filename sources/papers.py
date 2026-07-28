"""
OmniScraper - Paper sources: arXiv API, Semantic Scholar API.
"""
import xml.etree.ElementTree as ET
from datetime import date

from sources.base import RawItem, BaseSource, filter_unseen_items
from utils import fetch_url, fetch_json


class ArxivSource(BaseSource):
    """Fetch recent papers from arXiv API."""
    name = "arxiv"
    pipeline = "papers"

    CATEGORIES = ["cs.AI", "cs.CL", "cs.LG", "cs.CV", "q-fin.ST"]

    def fetch_items(self) -> list[RawItem]:
        items = []
        for cat in self.CATEGORIES:
            url = (
                f"http://export.arxiv.org/api/query?"
                f"search_query=cat:{cat}&sortBy=submittedDate"
                f"&sortOrder=descending&max_results=30"
            )
            xml_text = fetch_url(url, timeout=20)
            if not xml_text:
                continue
            items.extend(self._parse_feed(xml_text))
        return filter_unseen_items(items)

    def _parse_feed(self, xml_text: str) -> list[RawItem]:
        items = []
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        try:
            root = ET.fromstring(xml_text)
            for entry in root.findall("atom:entry", ns):
                title = (entry.findtext("atom:title", "", ns) or "").strip()
                title = " ".join(title.split())  # collapse whitespace
                link_el = entry.find("atom:id", ns)
                url = (link_el.text or "").strip() if link_el is not None else ""
                summary = (entry.findtext("atom:summary", "", ns) or "").strip()
                published = (entry.findtext("atom:published", "", ns) or "")[:10]

                authors = []
                for author_el in entry.findall("atom:author", ns):
                    name = author_el.findtext("atom:name", "", ns)
                    if name:
                        authors.append(name.strip())

                categories = []
                for cat_el in entry.findall("atom:category", ns):
                    term = cat_el.get("term", "")
                    if term:
                        categories.append(term)

                raw_text = f"{title} {summary} {' '.join(authors)} {' '.join(categories)}"

                items.append(RawItem(
                    title=title,
                    url=url,
                    description=summary[:500],
                    source="arxiv",
                    language="en",
                    published_at=published or date.today().isoformat(),
                    raw_text=raw_text,
                ))
        except ET.ParseError:
            pass
        return items


class SemanticScholarSource(BaseSource):
    """Fetch trending papers from Semantic Scholar API."""
    name = "semantic_scholar"
    pipeline = "papers"

    SEARCH_QUERIES = [
        "large language model",
        "Vietnamese NLP",
        "financial machine learning",
    ]

    def fetch_items(self) -> list[RawItem]:
        items = []
        for query in self.SEARCH_QUERIES:
            url = (
                "https://api.semanticscholar.org/graph/v1/paper/search?"
                f"query={query.replace(' ', '+')}"
                "&fields=title,abstract,url,year,authors"
                "&limit=20&sort=relevance"
            )
            data = fetch_json(url, timeout=15)
            if not data or "data" not in data:
                continue

            for paper in data["data"]:
                title = paper.get("title", "")
                abstract = paper.get("abstract", "") or ""
                paper_url = paper.get("url", "")
                authors = [a.get("name", "") for a in (paper.get("authors") or [])]
                year = paper.get("year", "")

                items.append(RawItem(
                    title=title,
                    url=paper_url,
                    description=abstract[:500],
                    source="semantic_scholar",
                    language="en",
                    published_at=f"{year}-01-01" if year else date.today().isoformat(),
                    raw_text=f"{title} {abstract} {' '.join(authors)}",
                ))
        return filter_unseen_items(items)


class PaperSources:
    """Aggregate all paper sources."""

    def fetch_all(self) -> list[RawItem]:
        items = []
        for src_cls in [ArxivSource, SemanticScholarSource]:
            try:
                src = src_cls()
                items.extend(src.fetch_items())
            except Exception:
                continue
        return items

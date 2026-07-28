"""
OmniScraper - Base source interface + CustomWebSource for user-added URLs.
"""
from typing import TypedDict
from datetime import date

from utils import fetch_url, html_to_text, filter_unseen


class RawItem(TypedDict):
    title: str
    url: str
    description: str
    source: str        # e.g. "arxiv", "hackernews", "custom"
    language: str      # "en", "vi", "zh", "ja"
    published_at: str  # ISO date string
    raw_text: str      # searchable concatenated text


class BaseSource:
    """Abstract base for all source fetchers."""
    name: str = "base"
    pipeline: str = "news"  # "jobs" | "papers" | "news"

    def fetch_items(self) -> list[RawItem]:
        raise NotImplementedError


class CustomWebSource(BaseSource):
    """Scrape a user-added website URL for items."""
    name = "custom"

    def __init__(self, url: str, source_name: str, pipeline: str,
                 language: str = "en"):
        self.url = url
        self.source_name = source_name
        self.pipeline = pipeline
        self.language = language

    def fetch_items(self) -> list[RawItem]:
        html = fetch_url(self.url)
        if not html or len(html) < 200:
            return []

        text = html_to_text(html, min_line_len=30)
        if not text:
            return []

        # Extract title from HTML
        import re
        title_match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.I)
        title = title_match.group(1).strip() if title_match else self.source_name

        # Extract links that look like job/article pages
        links = re.findall(
            r'href=["\']([^"\']+)["\']',
            html
        )
        # Filter to same-domain links that look like content pages
        from urllib.parse import urljoin, urlparse
        base_domain = urlparse(self.url).netloc
        items = []

        for link in links:
            full_url = urljoin(self.url, link)
            parsed = urlparse(full_url)
            if parsed.netloc != base_domain:
                continue
            # Skip assets, anchors, login pages
            path = parsed.path.lower()
            if any(ext in path for ext in [".css", ".js", ".png", ".jpg", ".svg"]):
                continue
            if any(skip in path for skip in ["/login", "/signup", "/auth", "#"]):
                continue
            # Must have some path depth (not just homepage)
            if len(path.strip("/")) < 3:
                continue

            items.append(RawItem(
                title=path.split("/")[-1].replace("-", " ").title()[:100],
                url=full_url,
                description="",
                source=f"custom:{self.source_name}",
                language=self.language,
                published_at=date.today().isoformat(),
                raw_text=path,
            ))

        # Deduplicate and limit
        seen_urls = set()
        unique = []
        for item in items:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                unique.append(item)
        return filter_unseen_items(unique[:50])


def filter_unseen_items(items: list[RawItem]) -> list[RawItem]:
    """Remove already-processed items."""
    urls = [it["url"] for it in items]
    unseen = set(filter_unseen(urls))
    return [it for it in items if it["url"] in unseen]

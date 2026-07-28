"""
OmniScraper - News sources: HackerNews API, NewsAPI, TechCrunch RSS.
"""
import xml.etree.ElementTree as ET
from datetime import date, datetime

from sources.base import RawItem, BaseSource, filter_unseen_items
from utils import fetch_url, fetch_json


class HackerNewsSource(BaseSource):
    """Fetch top/new stories from HackerNews API."""
    name = "hackernews"
    pipeline = "news"

    def fetch_items(self) -> list[RawItem]:
        # Top stories endpoint (returns list of IDs)
        ids = fetch_json("https://hacker-news.firebaseio.com/v0/topstories.json")
        if not ids:
            return []

        items = []
        for story_id in ids[:60]:  # check top 60
            story = fetch_json(
                f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json"
            )
            if not story or story.get("type") != "story":
                continue
            title = story.get("title", "")
            url = story.get("url", f"https://news.ycombinator.com/item?id={story_id}")
            text = f"{title} {story.get('text', '')}"

            items.append(RawItem(
                title=title,
                url=url,
                description=story.get("text", "")[:500],
                source="hackernews",
                language="en",
                published_at=datetime.fromtimestamp(
                    story.get("time", 0)
                ).strftime("%Y-%m-%d") if story.get("time") else date.today().isoformat(),
                raw_text=text,
            ))
        return filter_unseen_items(items)


class NewsAPISource(BaseSource):
    """Fetch from NewsAPI.org (requires API key)."""
    name = "newsapi"
    pipeline = "news"

    def fetch_items(self) -> list[RawItem]:
        from config.settings import NEWSAPI_KEY
        if not NEWSAPI_KEY:
            return []

        url = (
            "https://newsapi.org/v2/top-headlines?"
            "category=technology&language=en&pageSize=50"
            f"&apiKey={NEWSAPI_KEY}"
        )
        data = fetch_json(url)
        if not data or data.get("status") != "ok":
            return []

        items = []
        for article in data.get("articles", []):
            title = article.get("title", "")
            desc = article.get("description", "") or ""
            items.append(RawItem(
                title=title,
                url=article.get("url", ""),
                description=desc[:500],
                source="newsapi",
                language="en",
                published_at=article.get("publishedAt", "")[:10],
                raw_text=f"{title} {desc} {article.get('content', '')}",
            ))
        return filter_unseen_items(items)


class TechCrunchRSSSource(BaseSource):
    """Fetch from TechCrunch RSS feed."""
    name = "techcrunch"
    pipeline = "news"

    RSS_URL = "https://techcrunch.com/feed/"

    def fetch_items(self) -> list[RawItem]:
        xml_text = fetch_url(self.RSS_URL, timeout=15)
        if not xml_text:
            return []

        items = []
        try:
            root = ET.fromstring(xml_text)
            for item_el in root.iter("item"):
                title = (item_el.findtext("title") or "").strip()
                link = (item_el.findtext("link") or "").strip()
                desc = (item_el.findtext("description") or "").strip()
                pub_date = (item_el.findtext("pubDate") or "")

                items.append(RawItem(
                    title=title,
                    url=link,
                    description=desc[:500],
                    source="techcrunch",
                    language="en",
                    published_at=pub_date[:10] if pub_date else date.today().isoformat(),
                    raw_text=f"{title} {desc}",
                ))
        except ET.ParseError:
            pass
        return filter_unseen_items(items)


class NewsSources:
    """Aggregate all news sources."""

    def fetch_all(self) -> list[RawItem]:
        items = []
        for src_cls in [HackerNewsSource, NewsAPISource, TechCrunchRSSSource]:
            try:
                src = src_cls()
                items.extend(src.fetch_items())
            except Exception:
                continue
        return items

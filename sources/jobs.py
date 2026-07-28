"""
OmniScraper - Job sources: RemoteOK API, GitHub Jobs, WeWorkRemotely RSS.
"""
import xml.etree.ElementTree as ET
from datetime import date

from sources.base import RawItem, BaseSource, filter_unseen_items
from utils import fetch_url, fetch_json


class RemoteOKSource(BaseSource):
    """Fetch remote jobs from RemoteOK API."""
    name = "remoteok"
    pipeline = "jobs"

    def fetch_items(self) -> list[RawItem]:
        data = fetch_json(
            "https://remoteok.com/api",
            headers={"Accept": "application/json"}
        )
        if not data or not isinstance(data, list):
            return []

        items = []
        for job in data[1:51]:  # skip first meta item, take 50
            if not isinstance(job, dict):
                continue
            title = job.get("position", "")
            company = job.get("company", "")
            tags = job.get("tags", []) or []
            desc = job.get("description", "") or ""
            url = job.get("url", "")
            pub_date = job.get("date", "")[:10]

            raw_text = f"{title} {company} {' '.join(tags)} {desc[:300]}"

            items.append(RawItem(
                title=f"{title} at {company}" if company else title,
                url=url,
                description=desc[:500],
                source="remoteok",
                language="en",
                published_at=pub_date or date.today().isoformat(),
                raw_text=raw_text,
            ))
        return filter_unseen_items(items)


class WeWorkRemotelySource(BaseSource):
    """Fetch from WeWorkRemotely RSS."""
    name = "weworkremotely"
    pipeline = "jobs"

    RSS_URLS = [
        "https://weworkremotely.com/categories/remote-programming-jobs.rss",
        "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
    ]

    def fetch_items(self) -> list[RawItem]:
        items = []
        for rss_url in self.RSS_URLS:
            xml_text = fetch_url(rss_url, timeout=15)
            if not xml_text:
                continue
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
                        source="weworkremotely",
                        language="en",
                        published_at=pub_date[:10] if pub_date else date.today().isoformat(),
                        raw_text=f"{title} {desc}",
                    ))
            except ET.ParseError:
                continue
        return filter_unseen_items(items)


class GitHubJobsSource(BaseSource):
    """Fetch from GitHub trending repos (as job signal proxy)."""
    name = "github"
    pipeline = "jobs"

    def fetch_items(self) -> list[RawItem]:
        # GitHub Jobs API is deprecated; use repos with "hiring" topic
        url = (
            "https://api.github.com/search/repositories?"
            "q=topic:hiring+topic:remote&sort=updated&per_page=20"
        )
        data = fetch_json(url, timeout=15)
        if not data or "items" not in data:
            return []

        items = []
        for repo in data["items"]:
            title = repo.get("full_name", "")
            desc = repo.get("description", "") or ""
            html_url = repo.get("html_url", "")

            items.append(RawItem(
                title=f"[Hiring] {title}",
                url=html_url,
                description=desc[:500],
                source="github",
                language="en",
                published_at=repo.get("updated_at", "")[:10],
                raw_text=f"{title} {desc} hiring remote",
            ))
        return filter_unseen_items(items)


class JobSources:
    """Aggregate all job sources."""

    def fetch_all(self) -> list[RawItem]:
        items = []
        for src_cls in [RemoteOKSource, WeWorkRemotelySource, GitHubJobsSource]:
            try:
                src = src_cls()
                items.extend(src.fetch_items())
            except Exception:
                continue
        return items

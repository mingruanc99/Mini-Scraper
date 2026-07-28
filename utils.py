"""
OmniScraper - Shared utilities: HTTP fetch, slug, dedup, rate-limit.
"""
import json
import re
import ssl
import time
import urllib.request
import urllib.parse
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path

from config.settings import STATE_DIR, USER_AGENT


# ===========================================================================
# HTTP FETCH
# ===========================================================================

def fetch_url(url: str, timeout: int = 20, headers: dict = None) -> str:
    """Fetch URL content. Returns response body or empty string on error."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    hdrs = {"User-Agent": USER_AGENT, "Accept-Language": "en,vi;q=0.9"}
    if headers:
        hdrs.update(headers)

    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def fetch_json(url: str, timeout: int = 15, headers: dict = None) -> dict | list | None:
    """Fetch JSON from URL. Returns parsed JSON or None on error."""
    body = fetch_url(url, timeout=timeout, headers=headers)
    if not body:
        return None
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return None


# ===========================================================================
# HTML TEXT EXTRACTION
# ===========================================================================

class TextExtractor(HTMLParser):
    """Extract plain text from HTML, skip script/style."""
    SKIP = {"script", "style", "noscript", "nav", "footer", "header"}
    BLOCK = {"p", "h1", "h2", "h3", "h4", "br", "li", "div", "article"}

    def __init__(self):
        super().__init__()
        self._skip = 0
        self._lines: list[str] = []
        self._buf = ""

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        if tag in self.BLOCK and self._buf.strip():
            self._lines.append(self._buf.strip())
            self._buf = ""

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        if tag in self.BLOCK and self._buf.strip():
            self._lines.append(self._buf.strip())
            self._buf = ""

    def handle_data(self, data):
        if self._skip == 0:
            self._buf += data

    def get_text(self, min_len: int = 20) -> str:
        if self._buf.strip():
            self._lines.append(self._buf.strip())
        return "\n".join(l for l in self._lines if len(l) >= min_len)


def html_to_text(html: str, min_line_len: int = 20) -> str:
    """Convert HTML to plain text."""
    ext = TextExtractor()
    ext.feed(html)
    return ext.get_text(min_len=min_line_len)


# ===========================================================================
# SLUG & TEXT UTILS
# ===========================================================================

def slugify(text: str, max_len: int = 60) -> str:
    """Convert text to URL-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text[:max_len]


# ===========================================================================
# DEDUPLICATION
# ===========================================================================

_SEEN_FILE = STATE_DIR / "seen.json"
_SEEN_MAX_AGE_DAYS = 30


def _load_seen() -> dict:
    if _SEEN_FILE.exists():
        try:
            with open(_SEEN_FILE, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def _save_seen(seen: dict):
    with open(_SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False)


def is_seen(url: str) -> bool:
    """Check if URL was already processed."""
    seen = _load_seen()
    return url in seen


def mark_seen(url: str):
    """Mark URL as processed."""
    seen = _load_seen()
    seen[url] = date.today().isoformat()
    # Prune old entries
    cutoff = (date.today() - timedelta(days=_SEEN_MAX_AGE_DAYS)).isoformat()
    seen = {k: v for k, v in seen.items() if v >= cutoff}
    _save_seen(seen)


def filter_unseen(urls: list[str]) -> list[str]:
    """Return only URLs not yet seen."""
    seen = _load_seen()
    return [u for u in urls if u not in seen]


# ===========================================================================
# BUDGET TRACKING
# ===========================================================================

_BUDGET_FILE = STATE_DIR / "budget.json"


def get_today_calls() -> int:
    """Get number of AI calls made today."""
    if not _BUDGET_FILE.exists():
        return 0
    try:
        with open(_BUDGET_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("date") == date.today().isoformat():
            return data.get("calls", 0)
    except (json.JSONDecodeError, OSError):
        pass
    return 0


def increment_calls() -> int:
    """Increment today's call count. Returns new total."""
    today_str = date.today().isoformat()
    data = {"date": today_str, "calls": 0, "cost_usd": 0.0}
    if _BUDGET_FILE.exists():
        try:
            with open(_BUDGET_FILE, encoding="utf-8") as f:
                data = json.load(f)
            if data.get("date") != today_str:
                data = {"date": today_str, "calls": 0, "cost_usd": 0.0}
        except (json.JSONDecodeError, OSError):
            pass

    data["calls"] = data.get("calls", 0) + 1
    data["cost_usd"] = data["calls"] * 0.007  # ~$0.007 per call estimate

    with open(_BUDGET_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return data["calls"]


def budget_remaining() -> dict:
    """Return budget status."""
    from config.settings import load_runtime_config
    cfg = load_runtime_config()
    calls = get_today_calls()
    max_calls = cfg["max_calls_per_day"]
    return {
        "calls_today": calls,
        "max_calls": max_calls,
        "remaining": max(0, max_calls - calls),
        "budget_monthly": cfg["budget_monthly_usd"],
        "model": cfg["claude_model"],
    }

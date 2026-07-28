"""
OmniScraper - Telegram push digest sender.
Sends scheduled daily summaries of extracted items.
"""
import json
import ssl
import urllib.request
import urllib.parse

from config.settings import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

MAX_MSG_LEN = 4000


def tg_send(text: str, token: str = None, chat_id: str = None) -> bool:
    """Send a single Telegram message. Returns True on success."""
    token = token or TELEGRAM_TOKEN
    chat_id = chat_id or TELEGRAM_CHAT_ID

    if not token or not chat_id:
        print("[Telegram] Missing token or chat_id")
        return False

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": "true",
    }).encode()

    try:
        req = urllib.request.Request(url, data=data, method="POST")
        with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
            result = json.loads(resp.read())
            return result.get("ok", False)
    except Exception as e:
        print(f"[Telegram] Error: {e}")
        return False


def send_long_message(text: str, token: str = None, chat_id: str = None) -> bool:
    """Split and send message if exceeds Telegram limit."""
    if len(text) <= MAX_MSG_LEN:
        return tg_send(text, token, chat_id)

    parts = []
    current = ""
    for line in text.splitlines():
        if len(current) + len(line) + 1 > MAX_MSG_LEN:
            parts.append(current.strip())
            current = line + "\n"
        else:
            current += line + "\n"
    if current.strip():
        parts.append(current.strip())

    success = True
    for part in parts:
        if not tg_send(part, token, chat_id):
            success = False
    return success


def format_digest(pipeline: str, items: list[dict]) -> str:
    """Format extracted items into a Telegram digest message."""
    pipeline_emoji = {"jobs": "💼", "papers": "📄", "news": "📰"}
    pipeline_labels = {"jobs": "TUYEN DUNG", "papers": "NGHIEN CUU", "news": "TIN TUC"}

    emoji = pipeline_emoji.get(pipeline, "📋")
    label = pipeline_labels.get(pipeline, pipeline.upper())

    if not items:
        return f"{emoji} *{label}* - Hom nay khong co muc moi."

    lines = [f"{emoji} *{label}* - {len(items)} muc moi\n"]

    for i, item in enumerate(items[:10], 1):
        title = item.get("title_vi", item.get("title", ""))[:80]
        source = item.get("source_name", item.get("source", ""))
        score = item.get("relevance_score", item.get("filter_score", 0))
        url = item.get("source_url", item.get("url", ""))

        lines.append(f"{i}. *{title}*")
        if source:
            lines.append(f"   _{source}_ | Diem: {score}")
        if url:
            lines.append(f"   [Link]({url})")
        lines.append("")

    return "\n".join(lines)


def send_digest(pipeline: str = None, items_by_pipeline: dict = None):
    """
    Send digest for one or all pipelines.
    items_by_pipeline: {"jobs": [...], "papers": [...], "news": [...]}
    """
    from config.settings import PIPELINES

    if items_by_pipeline is None:
        items_by_pipeline = {}

    pipelines = [pipeline] if pipeline else PIPELINES

    for p in pipelines:
        items = items_by_pipeline.get(p, [])
        msg = format_digest(p, items)
        send_long_message(msg)

    # Send budget status
    from utils import budget_remaining
    status = budget_remaining()
    status_msg = (
        f"\n📊 *Trang thai*: "
        f"{status['calls_today']}/{status['max_calls']} calls | "
        f"Con lai: {status['remaining']} | "
        f"Model: `{status['model']}`"
    )
    tg_send(status_msg)

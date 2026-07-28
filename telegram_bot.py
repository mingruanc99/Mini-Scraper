"""
OmniScraper - Interactive Telegram bot.
Commands: /jobs, /papers, /news, /search, /digest, /status,
          /add_source, /remove_source, /list_sources,
          /set_budget, /set_model, /help
Uses getUpdates long-polling (no webhook, no extra deps).
"""
import json
import ssl
import time
import urllib.request
import urllib.parse

from config.settings import (
    TELEGRAM_TOKEN, TELEGRAM_CHAT_ID,
    load_runtime_config, save_runtime_config,
    load_custom_sources, save_custom_sources, PIPELINES,
)
from utils import budget_remaining
from telegram_push import tg_send


def get_updates(token: str, offset: int = 0, timeout: int = 30) -> list:
    """Long-poll Telegram for new messages."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    url = (
        f"https://api.telegram.org/bot{token}/getUpdates?"
        f"offset={offset}&timeout={timeout}"
    )
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, context=ctx, timeout=timeout + 5) as resp:
            data = json.loads(resp.read())
            return data.get("result", [])
    except Exception:
        return []


# ===========================================================================
# COMMAND HANDLERS
# ===========================================================================

def cmd_help(args: list[str], chat_id: str) -> str:
    return """*OmniScraper Bot*

*Tim kiem:*
/jobs [keyword] - Tim viec lam moi
/papers [keyword] - Tim bai nghien cuu
/news [keyword] - Tim tin tuc

*Dieu khien:*
/digest - Gui tom tat ngay hom nay
/status - Trang thai he thong
/search <query> - Tim kiem tat ca pipelines

*Quan tri:*
/add\\_source <pipeline> <url> <name>
/remove\\_source <pipeline> <name>
/list\\_sources - Liet ke nguon tuy chinh
/set\\_budget <usd/thang>
/set\\_model <model\\_id>"""


def cmd_status(args: list[str], chat_id: str) -> str:
    status = budget_remaining()
    cfg = load_runtime_config()
    sources = load_custom_sources()
    custom_count = sum(len(v) for v in sources.values())

    return (
        f"📊 *Trang thai OmniScraper*\n\n"
        f"API calls hom nay: {status['calls_today']}/{status['max_calls']}\n"
        f"Con lai: {status['remaining']} calls\n"
        f"Budget: ${cfg['budget_monthly_usd']}/thang\n"
        f"Model: `{cfg['claude_model']}`\n"
        f"Nguon tuy chinh: {custom_count}"
    )


def cmd_jobs(args: list[str], chat_id: str) -> str:
    return _search_pipeline("jobs", args)


def cmd_papers(args: list[str], chat_id: str) -> str:
    return _search_pipeline("papers", args)


def cmd_news(args: list[str], chat_id: str) -> str:
    return _search_pipeline("news", args)


def cmd_search(args: list[str], chat_id: str) -> str:
    if not args:
        return "Su dung: /search <tu khoa>"
    query = " ".join(args)
    results = []
    for pipeline in PIPELINES:
        results.append(_search_pipeline(pipeline, args))
    return "\n\n".join(results)


def cmd_digest(args: list[str], chat_id: str) -> str:
    return "Dang tao digest... Chay /status de kiem tra."


def cmd_add_source(args: list[str], chat_id: str) -> str:
    # /add_source <pipeline> <url> <name>
    if len(args) < 3:
        return "Su dung: /add\\_source <jobs|papers|news> <url> <ten>"
    pipeline = args[0].lower()
    if pipeline not in PIPELINES:
        return f"Pipeline khong hop le. Chon: {', '.join(PIPELINES)}"

    url = args[1]
    name = " ".join(args[2:])

    sources = load_custom_sources()
    # Check duplicate
    for s in sources[pipeline]:
        if s["url"] == url:
            return f"Nguon nay da ton tai: {name}"

    sources[pipeline].append({
        "url": url,
        "name": name,
        "language": "auto",
    })
    save_custom_sources(sources)
    return f"Da them: *{name}* vao pipeline `{pipeline}`"


def cmd_remove_source(args: list[str], chat_id: str) -> str:
    # /remove_source <pipeline> <name>
    if len(args) < 2:
        return "Su dung: /remove\\_source <jobs|papers|news> <ten>"
    pipeline = args[0].lower()
    if pipeline not in PIPELINES:
        return f"Pipeline khong hop le."

    name = " ".join(args[1:]).lower()
    sources = load_custom_sources()
    before = len(sources[pipeline])
    sources[pipeline] = [
        s for s in sources[pipeline]
        if s["name"].lower() != name
    ]
    after = len(sources[pipeline])

    if before == after:
        return f"Khong tim thay nguon: {name}"

    save_custom_sources(sources)
    return f"Da xoa nguon: *{name}* khoi `{pipeline}`"


def cmd_list_sources(args: list[str], chat_id: str) -> str:
    sources = load_custom_sources()
    lines = ["*Nguon tuy chinh:*\n"]
    for pipeline in PIPELINES:
        items = sources.get(pipeline, [])
        lines.append(f"*{pipeline}* ({len(items)}):")
        for s in items:
            lines.append(f"  - {s['name']}: {s['url']}")
    if sum(len(v) for v in sources.values()) == 0:
        lines.append("_Chua co nguon nao. Dung /add\\_source de them._")
    return "\n".join(lines)


def cmd_set_budget(args: list[str], chat_id: str) -> str:
    if not args:
        return "Su dung: /set\\_budget <so USD/thang>"
    try:
        budget = float(args[0])
    except ValueError:
        return "Gia tri khong hop le. Vi du: /set\\_budget 10"

    cfg = load_runtime_config()
    cfg["budget_monthly_usd"] = budget
    # Recalculate daily cap: ~$0.007/call
    cfg["max_calls_per_day"] = max(5, int((budget / 30) / 0.007))
    save_runtime_config(cfg)

    return (
        f"Da cap nhat budget: *${budget}/thang*\n"
        f"Max calls/ngay: {cfg['max_calls_per_day']}"
    )


def cmd_set_model(args: list[str], chat_id: str) -> str:
    if not args:
        return "Su dung: /set\\_model <model\\_id>\nVi du: claude-sonnet-4-5, claude-haiku-4-5-20251001"
    model = args[0]
    cfg = load_runtime_config()
    cfg["claude_model"] = model
    save_runtime_config(cfg)
    return f"Da chuyen model: `{model}`"


def cmd_unknown(args: list[str], chat_id: str) -> str:
    return "Lenh khong hop le. Dung /help de xem danh sach."


# ===========================================================================
# PIPELINE SEARCH (local wiki files)
# ===========================================================================

def _search_pipeline(pipeline: str, args: list[str]) -> str:
    """Search local wiki files for a pipeline, optionally filtered by keyword."""
    from pathlib import Path
    from config.settings import WIKI_DIR

    keyword = " ".join(args).lower() if args else ""
    pipeline_dir = WIKI_DIR / pipeline

    if not pipeline_dir.exists():
        return f"_{pipeline}: chua co du lieu. Chay /digest truoc._"

    # Find recent markdown files
    md_files = sorted(pipeline_dir.rglob("*.md"), reverse=True)[:20]

    results = []
    for f in md_files:
        if f.name.endswith("_index.md"):
            continue
        content = f.read_text(encoding="utf-8", errors="replace")[:500]
        if keyword and keyword not in content.lower():
            continue
        # Extract title from first # line
        for line in content.splitlines():
            if line.startswith("# "):
                results.append(line[2:].strip())
                break

    emoji = {"jobs": "💼", "papers": "📄", "news": "📰"}.get(pipeline, "📋")
    if not results:
        return f"{emoji} *{pipeline}*: Khong tim thay ket qua."

    lines = [f"{emoji} *{pipeline.upper()}* - {len(results)} ket qua:\n"]
    for i, title in enumerate(results[:8], 1):
        lines.append(f"{i}. {title}")

    return "\n".join(lines)


# ===========================================================================
# BOT MAIN LOOP
# ===========================================================================

COMMANDS = {
    "/help": cmd_help,
    "/start": cmd_help,
    "/status": cmd_status,
    "/jobs": cmd_jobs,
    "/papers": cmd_papers,
    "/news": cmd_news,
    "/search": cmd_search,
    "/digest": cmd_digest,
    "/add_source": cmd_add_source,
    "/remove_source": cmd_remove_source,
    "/list_sources": cmd_list_sources,
    "/set_budget": cmd_set_budget,
    "/set_model": cmd_set_model,
}


def handle_message(text: str, chat_id: str) -> str:
    """Route message to command handler."""
    parts = text.strip().split()
    if not parts:
        return ""
    cmd = parts[0].lower().split("@")[0]  # handle /cmd@botname
    args = parts[1:]
    handler = COMMANDS.get(cmd, cmd_unknown)
    return handler(args, chat_id)


def start_bot():
    """Run the Telegram bot with long-polling."""
    token = TELEGRAM_TOKEN
    if not token:
        print("[Bot] TELEGRAM_TOKEN not set. Cannot start bot.")
        return

    print("[Bot] OmniScraper bot started. Waiting for messages...")
    offset = 0

    while True:
        try:
            updates = get_updates(token, offset=offset, timeout=30)
            for update in updates:
                offset = update["update_id"] + 1
                msg = update.get("message", {})
                text = msg.get("text", "")
                chat_id = str(msg.get("chat", {}).get("id", ""))

                if not text or not chat_id:
                    continue

                response = handle_message(text, chat_id)
                if response:
                    tg_send(response, token=token, chat_id=chat_id)

        except KeyboardInterrupt:
            print("\n[Bot] Stopped.")
            break
        except Exception as e:
            print(f"[Bot] Error: {e}")
            time.sleep(5)

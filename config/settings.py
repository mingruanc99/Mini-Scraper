"""
OmniScraper - Config with multilingual keywords, API keys, budget settings.
"""
import os
import json
from pathlib import Path

# === Paths ===
BASE_DIR = Path(__file__).resolve().parent.parent
STATE_DIR = BASE_DIR / ".state"
WIKI_DIR = BASE_DIR.parent / "vibe-stock-main" / "wiki" / "omniscraper"

STATE_DIR.mkdir(parents=True, exist_ok=True)

# === Telegram ===
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# === Claude API ===
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL_DEFAULT = "claude-sonnet-4-5"

# === External APIs ===
NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY", "")

# === Budget & Limits (overridable via runtime_config.json) ===
BUDGET_MONTHLY_USD = 5.0
MAX_AI_CALLS_PER_DAY = 20
FILTER_THRESHOLD = 3

# === Pipelines ===
PIPELINES = ["jobs", "papers", "news"]

# === HTTP ===
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)

# ===========================================================================
# MULTILINGUAL KEYWORD DICTIONARY
# KEYWORDS[pipeline][language] = [(keyword, weight), ...]
# Item passes filter if sum(matched weights) >= FILTER_THRESHOLD
# ===========================================================================

KEYWORDS = {
    "jobs": {
        "en": [
            ("machine learning", 3), ("data engineer", 3),
            ("python developer", 2), ("AI engineer", 3),
            ("backend", 1), ("full-stack", 1), ("remote", 2),
            ("senior", 1), ("staff engineer", 2), ("quantitative", 2),
            ("deep learning", 3), ("MLOps", 2), ("cloud engineer", 2),
            ("software engineer", 1), ("NLP", 2),
            ("computer vision", 2), ("fintech", 2), ("robotics", 2),
        ],
        "vi": [
            ("ky su phan mem", 3), ("lap trinh vien", 2),
            ("tri tue nhan tao", 3), ("du lieu lon", 2),
            ("tuyen dung", 1), ("tu xa", 2), ("luong cao", 1),
            ("ky su du lieu", 3), ("hoc may", 3), ("Python", 2),
            ("fintech", 2), ("backend", 1),
        ],
        "zh": [
            ("机器学习", 3), ("数据工程师", 3),
            ("远程工作", 2), ("人工智能", 3),
            ("后端开发", 2), ("全栈", 1),
            ("高级工程师", 2), ("量化", 2),
            ("深度学习", 3), ("算法工程师", 3),
            ("自然语言处理", 2),
            ("计算机视觉", 2),
        ],
        "ja": [
            ("機械学習", 3), ("データエンジニア", 3),
            ("リモートワーク", 2),
            ("人工知能", 3), ("バックエンド", 2),
            ("フルスタック", 1),
            ("シニアエンジニア", 2),
            ("フィンテック", 2),
            ("深層学習", 3), ("アルゴリズム", 2),
            ("自然言語処理", 2),
        ],
    },
    "papers": {
        "en": [
            ("transformer", 2), ("large language model", 3), ("LLM", 3),
            ("reinforcement learning", 2), ("computer vision", 2),
            ("NLP", 2), ("diffusion model", 2), ("Vietnamese", 3),
            ("financial", 2), ("stock market", 3),
            ("quantitative finance", 3), ("deep learning", 2),
            ("attention mechanism", 2), ("GPT", 2),
            ("multimodal", 2), ("retrieval augmented", 2), ("agent", 2),
        ],
        "vi": [
            ("mo hinh ngon ngu lon", 3), ("hoc sau", 2),
            ("thi giac may tinh", 2), ("xu ly ngon ngu tu nhien", 2),
            ("chung khoan", 3), ("tai chinh", 2),
            ("tri tue nhan tao", 3), ("hoc tang cuong", 2),
        ],
        "zh": [
            ("大语言模型", 3), ("深度学习", 2),
            ("强化学习", 2), ("计算机视觉", 2),
            ("自然语言处理", 2), ("金融", 2),
            ("股票", 3), ("注意力机制", 2),
            ("多模态", 2),
        ],
        "ja": [
            ("大規模言語モデル", 3),
            ("深層学習", 2), ("強化学習", 2),
            ("自然言語処理", 2), ("金融", 2),
            ("株式", 3), ("注意機構", 2),
            ("マルチモーダル", 2),
        ],
    },
    "news": {
        "en": [
            ("Vietnam", 3), ("AI", 2), ("semiconductor", 2),
            ("fintech", 2), ("startup", 1), ("IPO", 2),
            ("regulation", 1), ("crypto", 1), ("stock market", 2),
            ("Southeast Asia", 2), ("ASEAN", 2),
            ("interest rate", 2), ("Federal Reserve", 2),
            ("trade war", 2), ("supply chain", 1), ("acquisition", 2),
        ],
        "vi": [
            ("chung khoan", 3), ("ngan hang", 2), ("bat dong san", 2),
            ("tri tue nhan tao", 2), ("khoi nghiep", 1), ("FDI", 2),
            ("dau tu", 2), ("kinh te", 1), ("lai suat", 2),
            ("ty gia", 2), ("xuat khau", 1), ("cong nghe", 1),
        ],
        "zh": [
            ("越南", 3), ("人工智能", 2),
            ("半导体", 2), ("金融科技", 2),
            ("东南亚", 2), ("股市", 2),
            ("经济", 1), ("利率", 2),
            ("贸易战", 2), ("供应链", 1),
            ("收购", 2),
        ],
        "ja": [
            ("ベトナム", 3), ("人工知能", 2),
            ("半導体", 2), ("フィンテック", 2),
            ("東南アジア", 2), ("株式市場", 2),
            ("経済", 1), ("金利", 2),
            ("サプライチェーン", 1),
            ("買収", 2),
        ],
    },
}


# ===========================================================================
# RUNTIME CONFIG - load/save overrides from .state/runtime_config.json
# ===========================================================================

def load_runtime_config() -> dict:
    path = STATE_DIR / "runtime_config.json"
    defaults = {
        "budget_monthly_usd": BUDGET_MONTHLY_USD,
        "max_calls_per_day": MAX_AI_CALLS_PER_DAY,
        "claude_model": CLAUDE_MODEL_DEFAULT,
    }
    if path.exists():
        try:
            with open(path, encoding="utf-8") as f:
                overrides = json.load(f)
            defaults.update(overrides)
        except (json.JSONDecodeError, OSError):
            pass
    return defaults


def save_runtime_config(config: dict):
    from datetime import datetime
    config["updated_at"] = datetime.now().isoformat()
    path = STATE_DIR / "runtime_config.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


# ===========================================================================
# CUSTOM SOURCES - user-added website URLs
# ===========================================================================

def load_custom_sources() -> dict:
    path = STATE_DIR / "custom_sources.json"
    defaults = {"jobs": [], "papers": [], "news": []}
    if path.exists():
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return defaults


def save_custom_sources(sources: dict):
    path = STATE_DIR / "custom_sources.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sources, f, indent=2, ensure_ascii=False)

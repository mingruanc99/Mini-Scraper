# OmniScraper - Instruction Manual

## Overview

OmniScraper is a multilingual, automated tracking system for Jobs, Research Papers, and Industry News across 4 languages (English, Vietnamese, Chinese, Japanese). It uses a "Filter-First" architecture to keep Claude API costs under $5/month.

## Architecture

```
Sources (API/RSS/Custom URLs)
    |
    v
Keyword Filter (4 languages, rejects 97%)
    |
    v
Claude AI Extraction (budget-capped, ~18 calls/day)
    |
    v
Obsidian Markdown Output ([[Vietnamese Entity Links]])
    |
    v
Telegram (Interactive Bot + Scheduled Digest)
```

## Installation

```bash
pip install -r requirements.txt
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Claude API key for AI extraction |
| `TELEGRAM_TOKEN` | Yes | Telegram bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Yes | Your Telegram chat ID |
| `NEWSAPI_KEY` | Optional | NewsAPI.org key for news source |

Set them in your shell:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
export TELEGRAM_TOKEN="123456:ABC..."
export TELEGRAM_CHAT_ID="621256005"
export NEWSAPI_KEY="your-newsapi-key"
```

Or on Windows:
```cmd
set ANTHROPIC_API_KEY=sk-ant-...
set TELEGRAM_TOKEN=123456:ABC...
set TELEGRAM_CHAT_ID=621256005
```

## Usage

### Run once (fetch, filter, extract, write markdown)
```bash
python main.py --once
```

### Run and send Telegram digest
```bash
python main.py --digest
```

### Start interactive Telegram bot
```bash
python main.py --bot
```

### Run a single pipeline
```bash
python main.py --pipeline jobs
python main.py --pipeline papers
python main.py --pipeline news
```

### Quiet mode (minimal output)
```bash
python main.py --once --quiet
```

## Telegram Bot Commands

### Search
- `/jobs [keyword]` - Show recent job listings
- `/papers [keyword]` - Show recent research papers
- `/news [keyword]` - Show recent tech/finance news
- `/search <query>` - Search across all pipelines

### Control
- `/digest` - Trigger immediate digest
- `/status` - System stats (calls, budget, model)

### Admin - Sources
- `/add_source <pipeline> <url> <name>` - Add custom website
- `/remove_source <pipeline> <name>` - Remove custom source
- `/list_sources` - List all custom sources

Examples:
```
/add_source jobs https://jobs.mihoyo.com miHoYo
/add_source news https://vnexpress.net/kinh-doanh VnExpress
/remove_source jobs miHoYo
```

### Admin - Budget & Model
- `/set_budget <USD/month>` - Change monthly budget
- `/set_model <model_id>` - Switch Claude model

Examples:
```
/set_budget 10
/set_model claude-haiku-4-5-20251001
/set_model claude-sonnet-4-5
```

## How to Add/Modify Sources and Models

You have TWO ways to manage sources and models:

### Option 1: Via Telegram (no code editing needed)

This is the easiest way. Just send commands to your bot:

```
/add_source jobs https://jobs.mihoyo.com miHoYo
/add_source jobs https://careers.google.com Google
/add_source papers https://paperswithcode.com PapersWithCode
/add_source news https://vnexpress.net/kinh-doanh VnExpress
/remove_source jobs miHoYo
/set_model claude-haiku-4-5-20251001
/set_budget 15
```

Changes take effect immediately and persist in `.state/custom_sources.json` and `.state/runtime_config.json`.

### Option 2: Edit code directly

**Add/modify sources in code:**

1. Open `config/settings.py`
2. The built-in sources are defined in `sources/jobs.py`, `sources/papers.py`, `sources/news.py`
3. To add a new API source, create a class inheriting `BaseSource`:

```python
# In sources/jobs.py, add:
class MyCustomJobSource(BaseSource):
    name = "my_source"
    pipeline = "jobs"

    def fetch_items(self) -> list[RawItem]:
        data = fetch_json("https://my-api.com/jobs")
        items = []
        for job in data:
            items.append(RawItem(
                title=job["title"],
                url=job["link"],
                description=job["desc"],
                source="my_source",
                language="en",
                published_at=job["date"],
                raw_text=f"{job['title']} {job['desc']}",
            ))
        return filter_unseen_items(items)
```

Then add it to the `JobSources.fetch_all()` method.

**Change AI model in code:**

Edit `config/settings.py`:
```python
CLAUDE_MODEL_DEFAULT = "claude-haiku-4-5-20251001"  # cheaper, faster
# or
CLAUDE_MODEL_DEFAULT = "claude-sonnet-4-5"          # better quality (default)
```

**Add keywords in code:**

Edit the `KEYWORDS` dict in `config/settings.py`:
```python
KEYWORDS["jobs"]["en"].append(("game developer", 3))
KEYWORDS["news"]["vi"].append(("nha dat", 2))
```

### Which method should I use?

| Action | Telegram | Code |
|--------|----------|------|
| Add a website to scrape | `/add_source` | Not needed |
| Remove a website | `/remove_source` | Not needed |
| Change budget | `/set_budget` | Edit settings.py |
| Change AI model | `/set_model` | Edit settings.py |
| Add new API source (e.g. LinkedIn) | Not possible | Add class in sources/*.py |
| Add keywords to filter | Not possible | Edit KEYWORDS in settings.py |
| Change filter threshold | Not possible | Edit FILTER_THRESHOLD in settings.py |

**Summary:** Use Telegram for day-to-day source/budget/model management. Edit code only when adding new API integrations or modifying keywords.

---

## How the Pipeline Works (Automation & Frequency)

### Is it automatic?

**No, it is NOT automatically running in the background by default.** You need to either:
1. Run it manually each time (`python main.py --once`)
2. Set up a scheduler to run it automatically (recommended)
3. Run the bot mode which stays alive (`python main.py --bot`)

### How often should I run it?

| Mode | Frequency | What it does |
|------|-----------|--------------|
| `--once` | 1-2x per day | Fetches new items, filters, extracts, saves markdown |
| `--digest` | 1x per day (morning) | Same as --once + sends Telegram summary |
| `--bot` | Always running | Listens for your commands, you trigger manually |

**Recommended setup:** Run `--digest` once per day via scheduler + keep `--bot` running for on-demand queries.

### Setting up automatic daily runs

**Windows Task Scheduler (your setup):**
```cmd
schtasks /create /tn "OmniScraper Daily" /tr "python C:\Users\stayhere_101\Documents\MiniScraper\main.py --digest" /sc daily /st 08:00
```

**Or via PowerShell:**
```powershell
$action = New-ScheduledTaskAction -Execute "python" -Argument "C:\Users\stayhere_101\Documents\MiniScraper\main.py --digest"
$trigger = New-ScheduledTaskTrigger -Daily -At 8am
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "OmniScraper"
```

**Linux/Mac crontab:**
```bash
# Run at 8am and 6pm daily
0 8,18 * * * cd /path/to/MiniScraper && python main.py --digest
```

### Running the bot 24/7

If you want the Telegram bot always available:

**Windows (run in background):**
```cmd
start /B python C:\Users\stayhere_101\Documents\MiniScraper\main.py --bot
```

**Or use `pythonw` (no terminal window):**
```cmd
pythonw C:\Users\stayhere_101\Documents\MiniScraper\main.py --bot
```

**Linux (systemd service or screen/tmux):**
```bash
screen -dmS omniscraper python main.py --bot
```

### Pipeline execution flow (what happens each run)

```
1. FETCH (~5-10 seconds)
   - Hit HackerNews API, arXiv API, RemoteOK, RSS feeds
   - Hit your custom sources (added via /add_source)
   - Result: ~200-650 raw items

2. FILTER (~instant)
   - Score each item against 4-language keyword dictionary
   - Items with score < 3 are rejected (97% rejection rate)
   - Result: ~10-20 items pass

3. AI EXTRACT (~30-60 seconds)
   - Send each passing item to Claude API
   - Claude returns: Vietnamese title, summary, entities, tags
   - Budget cap: stops after 20 calls (configurable)
   - Result: structured data for each item

4. WRITE (~instant)
   - Create Obsidian markdown file with [[entity links]]
   - Skip duplicates (URL dedup via seen.json)
   - Write daily index file

5. NOTIFY (if --digest)
   - Format results into Telegram messages
   - Send digest grouped by pipeline
   - Include budget status
```

**Total time per run:** 1-2 minutes depending on network speed and number of items.

**Deduplication:** Items are tracked by URL in `.state/seen.json` (30-day window). Running multiple times per day is safe — it won't process the same item twice.

---

## Filter-First Rule

The system processes ~650 raw items/day but only sends ~18 to Claude AI:

1. **Fetch**: Sources return raw items (titles, descriptions, URLs)
2. **Keyword Score**: Each item scored against 4-language keyword dictionary
3. **Threshold**: Only items with score >= 3 pass (configurable)
4. **Budget Cap**: Hard limit of 20 AI calls/day (configurable)

This keeps monthly cost at ~$4/month with default settings.

## Cost Estimation

| Budget | Max calls/day | Coverage |
|--------|---------------|----------|
| $5/mo  | 20 calls      | ~18 items/day extracted |
| $10/mo | 47 calls      | ~45 items/day extracted |
| $30/mo | 142 calls     | Full coverage |

Per-call cost: ~$0.007 (800 input tokens + 300 output tokens on claude-sonnet-4-5)

## Output Format

Files are written to: `wiki/omniscraper/{pipeline}/YYYY/MM/YYYY-MM-DD_slug.md`

Each file contains:
- YAML frontmatter (title, pipeline, source, date, tags)
- Vietnamese summary
- Entity links as `[[Vietnamese Entity Name]]` for Obsidian graph
- Tags for categorization

Example output:
```markdown
---
title: "Ky su hoc may tai Google DeepMind"
pipeline: jobs
source: remoteok
date: 2026-07-07
---

# Ky su hoc may tai Google DeepMind

## Tom tat
Google DeepMind tuyen ky su hoc may cap cao, lam viec tu xa...

## Thuc the lien quan
- **To chuc:** [[Google DeepMind]]
- **Cong nghe:** [[Hoc May]], [[Hoc Sau]]
- **Dia diem:** [[Luan Don]]
```

## Multilingual Keywords

Keywords are defined in `config/settings.py` under `KEYWORDS` dict. Structure:
```python
KEYWORDS[pipeline][language] = [(keyword, weight), ...]
```

Each keyword has a weight (1-3). An item passes if total matched weight >= 3.

To add keywords, edit `config/settings.py` directly.

## State Files

Located in `.state/` (auto-created, gitignore recommended):
- `budget.json` - Daily API call counter
- `seen.json` - URL deduplication (30-day window)
- `custom_sources.json` - User-added sources
- `runtime_config.json` - Budget/model overrides

## Scheduling (Cron)

Run digest daily at 8am:
```bash
# Linux/Mac crontab
0 8 * * * cd /path/to/MiniScraper && python main.py --digest

# Windows Task Scheduler
schtasks /create /tn "OmniScraper" /tr "python C:\path\to\MiniScraper\main.py --digest" /sc daily /st 08:00
```

## Data Sources

### Jobs
- RemoteOK API (remote tech jobs)
- WeWorkRemotely RSS (programming, DevOps)
- GitHub repos with "hiring" topic
- Custom URLs via /add_source

### Papers
- arXiv API (cs.AI, cs.CL, cs.LG, cs.CV, q-fin.ST)
- Semantic Scholar API (trending papers)
- Custom URLs via /add_source

### News
- HackerNews API (top stories)
- NewsAPI.org (tech headlines, requires key)
- TechCrunch RSS
- Custom URLs via /add_source

## Troubleshooting

**"Budget exceeded" message:**
- Wait until tomorrow (resets daily) or run `/set_budget <higher amount>`

**No items passing filter:**
- Lower threshold: edit `FILTER_THRESHOLD = 2` in settings.py
- Add more relevant keywords to the dictionary

**Telegram bot not responding:**
- Check TELEGRAM_TOKEN is valid
- Ensure bot was started with `/start` in Telegram
- Run `python main.py --bot` and check console for errors

**Empty wiki output:**
- Verify WIKI_DIR path exists in settings.py
- Check that at least one source is reachable (network/firewall)

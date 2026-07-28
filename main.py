"""
OmniScraper - Main orchestrator.

Usage:
    python -m main --once          # Run full pipeline once
    python -m main --digest        # Run pipeline + send Telegram digest
    python -m main --bot           # Start interactive Telegram bot
    python -m main --pipeline jobs # Run only one pipeline
"""
import argparse
import sys
from datetime import date
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config.settings import (
    PIPELINES, load_runtime_config, load_custom_sources,
)
from sources.base import CustomWebSource
from sources.jobs import JobSources
from sources.papers import PaperSources
from sources.news import NewsSources
from filter import keyword_filter, filter_stats
from ai_extract import batch_extract, can_extract
from output import write_obsidian, write_daily_index
from utils import budget_remaining


def run_pipeline(pipeline: str, verbose: bool = True) -> list[dict]:
    """
    Run a single pipeline: fetch -> filter -> extract -> write.
    Returns list of extracted items.
    """
    if verbose:
        print(f"\n{'='*50}")
        print(f"  Pipeline: {pipeline.upper()}")
        print(f"{'='*50}")

    # Step 1: Fetch from built-in sources
    if verbose:
        print(f"[1/4] Fetching from sources...")
    fetchers = {
        "jobs": JobSources,
        "papers": PaperSources,
        "news": NewsSources,
    }
    fetcher = fetchers.get(pipeline)
    if not fetcher:
        print(f"  Unknown pipeline: {pipeline}")
        return []

    raw_items = fetcher().fetch_all()

    # Step 1b: Fetch from custom sources
    custom_sources = load_custom_sources()
    for src_cfg in custom_sources.get(pipeline, []):
        try:
            custom = CustomWebSource(
                url=src_cfg["url"],
                source_name=src_cfg["name"],
                pipeline=pipeline,
                language=src_cfg.get("language", "en"),
            )
            raw_items.extend(custom.fetch_items())
        except Exception as e:
            if verbose:
                print(f"  Custom source error ({src_cfg['name']}): {e}")

    if verbose:
        print(f"  Fetched: {len(raw_items)} raw items")

    # Step 2: Keyword filter
    if verbose:
        print(f"[2/4] Filtering (threshold: keyword score >= 3)...")
    filtered = keyword_filter(raw_items, pipeline)
    if verbose:
        print(f"  {filter_stats(len(raw_items), len(filtered))}")

    if not filtered:
        if verbose:
            print("  No items passed filter. Done.")
        return []

    # Step 3: AI extraction
    if verbose:
        budget = budget_remaining()
        print(f"[3/4] AI extraction ({budget['remaining']} calls remaining)...")

    extracted = batch_extract(filtered, pipeline)
    if verbose:
        print(f"  Extracted: {len(extracted)} items")

    # Step 4: Write Obsidian markdown
    if verbose:
        print(f"[4/4] Writing Obsidian markdown...")
    written = 0
    for item in extracted:
        path = write_obsidian(item, pipeline)
        if path:
            written += 1
            if verbose:
                print(f"  -> {path.name}")

    if extracted:
        write_daily_index(pipeline, extracted)

    if verbose:
        print(f"  Written: {written} new files")

    return extracted


def run_all(pipelines: list[str] = None, verbose: bool = True) -> dict:
    """Run all (or specified) pipelines. Returns items by pipeline."""
    if pipelines is None:
        pipelines = PIPELINES

    results = {}
    for pipeline in pipelines:
        try:
            results[pipeline] = run_pipeline(pipeline, verbose=verbose)
        except Exception as e:
            print(f"  Pipeline '{pipeline}' error: {e}")
            results[pipeline] = []

    return results


def main():
    parser = argparse.ArgumentParser(description="OmniScraper - Multilingual tracker")
    parser.add_argument("--once", action="store_true",
                        help="Run full pipeline once and exit")
    parser.add_argument("--digest", action="store_true",
                        help="Run pipeline + send Telegram digest")
    parser.add_argument("--bot", action="store_true",
                        help="Start interactive Telegram bot")
    parser.add_argument("--pipeline", choices=PIPELINES,
                        help="Run only one specific pipeline")
    parser.add_argument("--quiet", action="store_true",
                        help="Minimal output")
    args = parser.parse_args()

    # Default to --once if no mode specified
    if not any([args.once, args.digest, args.bot]):
        args.once = True

    today = date.today()
    verbose = not args.quiet

    if verbose:
        print(f"\nOmniScraper - {today.strftime('%d/%m/%Y')}")
        cfg = load_runtime_config()
        print(f"Model: {cfg['claude_model']} | Budget: ${cfg['budget_monthly_usd']}/mo")
        print(f"Max calls/day: {cfg['max_calls_per_day']}")

    if args.bot:
        from telegram_bot import start_bot
        start_bot()
        return

    # Run pipelines
    pipelines = [args.pipeline] if args.pipeline else PIPELINES
    results = run_all(pipelines, verbose=verbose)

    # Summary
    total = sum(len(v) for v in results.values())
    if verbose:
        print(f"\n{'='*50}")
        print(f"  DONE: {total} items extracted across {len(pipelines)} pipelines")
        budget = budget_remaining()
        print(f"  Budget: {budget['calls_today']}/{budget['max_calls']} calls used today")
        print(f"{'='*50}")

    # Send digest if requested
    if args.digest:
        if verbose:
            print("\nSending Telegram digest...")
        from telegram_push import send_digest
        send_digest(items_by_pipeline=results)
        if verbose:
            print("Digest sent.")


if __name__ == "__main__":
    main()

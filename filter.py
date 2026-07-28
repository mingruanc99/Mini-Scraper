"""
OmniScraper - Multilingual keyword pre-filter.
Rejects 97%+ of raw items BEFORE they reach Claude AI.
This is the primary cost-control mechanism.
"""
import re
from config.settings import KEYWORDS, FILTER_THRESHOLD


def keyword_score(text: str, pipeline: str) -> int:
    """
    Score text against ALL language keyword lists for the given pipeline.
    Returns sum of matched keyword weights.
    Case-insensitive matching.
    """
    if not text:
        return 0

    text_lower = text.lower()
    score = 0
    pipeline_keywords = KEYWORDS.get(pipeline, {})

    for lang, kw_list in pipeline_keywords.items():
        for keyword, weight in kw_list:
            # Case-insensitive for Latin scripts, exact for CJK
            if keyword.lower() in text_lower:
                score += weight

    return score


def keyword_filter(items: list[dict], pipeline: str,
                   threshold: int = None) -> list[dict]:
    """
    Filter items by keyword score. Only items scoring >= threshold pass.
    Attaches 'filter_score' to each passing item.
    Returns filtered list sorted by score (highest first).
    """
    if threshold is None:
        threshold = FILTER_THRESHOLD

    passed = []
    for item in items:
        # Build searchable text from all available fields
        searchable = " ".join([
            item.get("title", ""),
            item.get("description", ""),
            item.get("raw_text", ""),
        ])

        score = keyword_score(searchable, pipeline)
        if score >= threshold:
            item["filter_score"] = score
            passed.append(item)

    # Sort by score descending (most relevant first)
    passed.sort(key=lambda x: x.get("filter_score", 0), reverse=True)
    return passed


def filter_stats(raw_count: int, filtered_count: int) -> str:
    """Return human-readable filter stats."""
    if raw_count == 0:
        return "0 items fetched"
    rejection_pct = ((raw_count - filtered_count) / raw_count) * 100
    return (
        f"{raw_count} fetched -> {filtered_count} passed "
        f"(rejected {rejection_pct:.0f}%)"
    )

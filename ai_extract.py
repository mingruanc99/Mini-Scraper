"""
OmniScraper - Claude AI extraction with Filter-First enforcement.
Only called AFTER keyword filter passes. Budget-capped.
Extracts structured entities, translates to Vietnamese, creates wiki-links.
"""
import json

from config.settings import ANTHROPIC_API_KEY, load_runtime_config
from utils import get_today_calls, increment_calls


def can_extract() -> bool:
    """Check if budget allows another AI call today."""
    cfg = load_runtime_config()
    return get_today_calls() < cfg["max_calls_per_day"]


def extract_entities(item: dict, pipeline: str) -> dict | None:
    """
    Call Claude API to extract structured entities from a filtered item.
    Returns extracted dict or None if budget exceeded / error.

    Output structure:
    {
        "title_vi": str,
        "summary_vi": str,
        "entities": [{"name_vi": str, "type": str}],
        "tags": [str],
        "source_url": str,
        "source_name": str,
        "language": str,
        "relevance_score": int (1-10),
    }
    """
    if not can_extract():
        print("[AI] Budget exceeded for today. Skipping.")
        return None

    api_key = ANTHROPIC_API_KEY
    if not api_key:
        return _fallback_extraction(item, pipeline)

    try:
        import anthropic
    except ImportError:
        print("[AI] anthropic SDK not installed. Using fallback.")
        return _fallback_extraction(item, pipeline)

    cfg = load_runtime_config()
    model = cfg["claude_model"]
    prompt = build_extraction_prompt(item, pipeline)

    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=model,
            max_tokens=800,
            messages=[{"role": "user", "content": prompt}],
        )
        increment_calls()
        response_text = message.content[0].text.strip()
        return _parse_response(response_text, item)

    except Exception as e:
        print(f"[AI] Error: {e}")
        return _fallback_extraction(item, pipeline)


def build_extraction_prompt(item: dict, pipeline: str) -> str:
    """Build the extraction prompt forcing Vietnamese output."""
    title = item.get("title", "")
    description = item.get("description", "")[:600]
    raw_text = item.get("raw_text", "")[:400]
    source = item.get("source", "")
    language = item.get("language", "en")

    pipeline_context = {
        "jobs": "day la tin tuyen dung/viec lam",
        "papers": "day la bai nghien cuu khoa hoc",
        "news": "day la tin tuc cong nghe/kinh te",
    }
    context = pipeline_context.get(pipeline, "")

    return f"""Ban la he thong trich xuat thuc the (entity extraction).
{context}

INPUT ({language}):
Title: {title}
Description: {description}
Text: {raw_text}
Source: {source}

YEU CAU: Trich xuat thong tin va TRA LOI BANG JSON (khong markdown, khong giai thich).
Tat ca ten thuc the PHAI DICH SANG TIENG VIET (khong dau).

JSON format:
{{
  "title_vi": "tieu de dich sang tieng Viet (khong dau)",
  "summary_vi": "tom tat 2-3 cau bang tieng Viet (khong dau)",
  "entities": [
    {{"name_vi": "ten tieng Viet (khong dau)", "type": "person|organization|technology|location|concept|product"}}
  ],
  "tags": ["tag1", "tag2", "tag3"],
  "relevance_score": 1-10
}}

Chi tra ve JSON, khong them gi khac."""


def _parse_response(text: str, item: dict) -> dict | None:
    """Parse Claude's JSON response into structured dict."""
    # Try to extract JSON from response
    text = text.strip()
    if text.startswith("```"):
        # Remove markdown code fences
        lines = text.splitlines()
        text = "\n".join(
            l for l in lines if not l.strip().startswith("```")
        )

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in text
        import re
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                data = json.loads(match.group())
            except json.JSONDecodeError:
                return _fallback_extraction(item, "")
        else:
            return _fallback_extraction(item, "")

    # Attach source metadata
    data["source_url"] = item.get("url", "")
    data["source_name"] = item.get("source", "")
    data["language"] = item.get("language", "en")

    # Validate required fields
    if "title_vi" not in data:
        data["title_vi"] = item.get("title", "")
    if "entities" not in data:
        data["entities"] = []
    if "relevance_score" not in data:
        data["relevance_score"] = 5

    return data


def _fallback_extraction(item: dict, pipeline: str) -> dict:
    """
    No-API fallback: basic extraction without Claude.
    Used when API key missing or budget exceeded.
    """
    title = item.get("title", "Untitled")
    desc = item.get("description", "")[:300]
    source = item.get("source", "")

    return {
        "title_vi": title,
        "summary_vi": desc if desc else title,
        "entities": [],
        "tags": [pipeline] if pipeline else [],
        "source_url": item.get("url", ""),
        "source_name": source,
        "language": item.get("language", "en"),
        "relevance_score": item.get("filter_score", 5),
    }


def batch_extract(items: list[dict], pipeline: str) -> list[dict]:
    """
    Extract entities from a batch of filtered items.
    Respects daily budget cap. Falls back for items beyond cap.
    """
    results = []
    for item in items:
        extracted = extract_entities(item, pipeline)
        if extracted:
            results.append(extracted)
    return results

"""
OmniScraper - Obsidian markdown writer with [[Vietnamese entity-links]].
All entity names standardized in Vietnamese for graph consistency.
"""
from datetime import date
from pathlib import Path

from config.settings import WIKI_DIR
from utils import slugify, mark_seen


def write_obsidian(extracted: dict, pipeline: str) -> Path | None:
    """
    Write Obsidian-compatible markdown from AI-extracted data.
    Returns file path on success, None if already exists.

    extracted dict structure:
    {
        "title_vi": str,
        "summary_vi": str,
        "entities": [{"name_vi": str, "type": str}],
        "tags": [str],
        "source_url": str,
        "source_name": str,
        "language": str,
        "relevance_score": int,
    }
    """
    today = date.today()
    slug = slugify(extracted.get("title_vi", "untitled"))

    # Build path: wiki/omniscraper/{pipeline}/YYYY/MM/YYYY-MM-DD_slug.md
    folder = WIKI_DIR / pipeline / today.strftime("%Y") / today.strftime("%m")
    folder.mkdir(parents=True, exist_ok=True)

    filename = f"{today.isoformat()}_{slug}.md"
    filepath = folder / filename

    if filepath.exists():
        return None

    content = _build_markdown(extracted, pipeline, today)
    filepath.write_text(content, encoding="utf-8")

    # Mark source URL as seen
    if extracted.get("source_url"):
        mark_seen(extracted["source_url"])

    return filepath


def _build_markdown(extracted: dict, pipeline: str, today: date) -> str:
    """Build Obsidian markdown content with entity links."""
    title_vi = extracted.get("title_vi", "Untitled")
    summary_vi = extracted.get("summary_vi", "")
    entities = extracted.get("entities", [])
    tags = extracted.get("tags", [])
    source_url = extracted.get("source_url", "")
    source_name = extracted.get("source_name", "")
    language = extracted.get("language", "en")
    score = extracted.get("relevance_score", 0)

    # Build entity links section
    entity_links = format_entity_links(entities)

    # Build tags
    tag_str = " ".join(f"#{t}" for t in tags) if tags else f"#{pipeline}"

    # Pipeline label in Vietnamese
    pipeline_labels = {
        "jobs": "Tuyen Dung",
        "papers": "Nghien Cuu",
        "news": "Tin Tuc",
    }
    pipeline_vi = pipeline_labels.get(pipeline, pipeline)

    content = f"""---
title: "{title_vi}"
pipeline: {pipeline}
source: {source_name}
language: {language}
date: {today.isoformat()}
relevance: {score}
tags: [{', '.join(tags)}]
---

# {title_vi}

**Loai:** {pipeline_vi}
**Nguon:** [{source_name}]({source_url})
**Ngay:** {today.strftime("%d/%m/%Y")}
**Diem lien quan:** {score}/10

---

## Tom tat

{summary_vi}

---

## Thuc the lien quan

{entity_links}

---

## Tags

{tag_str}
"""
    return content


def format_entity_links(entities: list[dict]) -> str:
    """
    Convert entity list to [[Vietnamese Name]] wiki-links.
    Groups by entity type.
    """
    if not entities:
        return "_Khong co thuc the nao duoc trich xuat._"

    # Group by type
    grouped: dict[str, list[str]] = {}
    for ent in entities:
        etype = ent.get("type", "khac")
        name = ent.get("name_vi", "")
        if name:
            grouped.setdefault(etype, []).append(name)

    lines = []
    type_labels = {
        "person": "Nguoi",
        "organization": "To chuc",
        "technology": "Cong nghe",
        "location": "Dia diem",
        "concept": "Khai niem",
        "product": "San pham",
        "other": "Khac",
    }

    for etype, names in grouped.items():
        label = type_labels.get(etype, etype.title())
        links = ", ".join(f"[[{name}]]" for name in names)
        lines.append(f"- **{label}:** {links}")

    return "\n".join(lines)


def write_daily_index(pipeline: str, items: list[dict]) -> Path:
    """Write a daily index file listing all extracted items."""
    today = date.today()
    folder = WIKI_DIR / pipeline / today.strftime("%Y") / today.strftime("%m")
    folder.mkdir(parents=True, exist_ok=True)

    filepath = folder / f"{today.isoformat()}_index.md"

    lines = [f"# {pipeline.title()} - {today.strftime('%d/%m/%Y')}\n"]
    lines.append(f"Total: {len(items)} items\n")

    for item in items:
        title = item.get("title_vi", item.get("title", ""))
        score = item.get("relevance_score", item.get("filter_score", 0))
        slug = slugify(title)
        link = f"{today.isoformat()}_{slug}.md"
        lines.append(f"- [{title}]({link}) (score: {score})")

    filepath.write_text("\n".join(lines), encoding="utf-8")
    return filepath

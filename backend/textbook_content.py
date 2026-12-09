"""Structured textbook chapter and section parser for extracted IIR textbook pages."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, TypedDict


class TextbookSection(TypedDict, total=False):
    heading: str
    content: str
    formula: str


class TextbookEntry(TypedDict):
    chapter: str
    reference_url: Optional[str]
    sections: List[TextbookSection]


_SAMPLE_PAGES_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_pages.json"
TEXTBOOK_URL_PREFIX = "https://ir-textbook.example.edu/"


@lru_cache(maxsize=1)
def _load_book_pages_map() -> Dict[str, str]:
    """Load textbook page-range labels keyed by canonical URL from sample_pages.json."""
    if not _SAMPLE_PAGES_PATH.exists():
        return {}
    try:
        payload = json.loads(_SAMPLE_PAGES_PATH.read_text(encoding="utf-8"))
        return {
            item["url"]: item["book_pages"]
            for item in payload.get("pages", [])
            if item.get("url") and item.get("book_pages")
        }
    except Exception:
        return {}


def _format_chapter_badge(url: str, title: str, headings: str) -> str:
    """Build a crisp chapter + section + book-page label from stored headings."""
    parts = [part.strip() for part in (headings or "").split("|") if part.strip()]
    chapter_part = parts[0] if parts else title
    section_part = parts[1] if len(parts) > 1 else ""
    book_pages = _load_book_pages_map().get(url, "")

    pieces = [chapter_part]
    if section_part and section_part != chapter_part:
        pieces.append(section_part)
    badge = " · ".join(pieces)
    if book_pages:
        badge = f"{badge} ({book_pages})"
    return badge


def _parse_body_sections(title: str, headings: str, body: str) -> List[TextbookSection]:
    """Split extracted textbook body into structured subsection blocks for reading."""
    text = (body or "").strip()
    if not text:
        return []

    parts = [part.strip() for part in (headings or "").split("|") if part.strip()]
    default_heading = parts[1] if len(parts) > 1 else (title or "Textbook Section")

    chunks = re.split(r"(?m)^###\s+(.+)$", text)
    sections: List[TextbookSection] = []

    intro = chunks[0].strip()
    if intro:
        sections.append({"heading": default_heading, "content": intro})

    for idx in range(1, len(chunks), 2):
        sub_heading = chunks[idx].strip()
        sub_body = chunks[idx + 1].strip() if idx + 1 < len(chunks) else ""
        if sub_body:
            sections.append({"heading": sub_heading, "content": sub_body})

    return sections


def get_textbook_entry_for_page(
    url: str,
    title: str = "",
    headings: str = "",
    body: str = "",
) -> Optional[TextbookEntry]:
    """Build structured textbook metadata and subsections for an indexed textbook page."""
    if not str(url or "").startswith(TEXTBOOK_URL_PREFIX):
        return None

    return {
        "chapter": _format_chapter_badge(url, title, headings),
        "reference_url": None,
        "sections": _parse_body_sections(title, headings, body),
    }


def get_textbook_entry(url: str) -> Optional[TextbookEntry]:
    """Fallback lookup by URL from sample_pages.json when PageData is not supplied."""
    if not _SAMPLE_PAGES_PATH.exists():
        return None
    try:
        payload = json.loads(_SAMPLE_PAGES_PATH.read_text(encoding="utf-8"))
        for item in payload.get("pages", []):
            if item.get("url") == url:
                return get_textbook_entry_for_page(
                    url=url,
                    title=item.get("title", ""),
                    headings=item.get("headings", ""),
                    body=item.get("body", ""),
                )
    except Exception:
        return None
    return None

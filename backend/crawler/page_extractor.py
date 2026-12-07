"""HTML page parser that extracts title, headings, body zones, and normalized hyperlinks."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List
from urllib.parse import urldefrag, urljoin, urlparse

from bs4 import BeautifulSoup

NOISE_TAGS = ("script", "style", "noscript", "svg", "iframe", "template")
HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")


@dataclass
class ExtractedPage:
    """Structured content and outgoing links extracted from an HTML document."""

    url: str
    title: str
    headings: str
    body: str
    links: List[str]


def _clean_whitespace(text: str) -> str:
    """Collapse consecutive whitespace characters into single spaces."""
    return re.sub(r"\s+", " ", text or "").strip()


def normalize_url(url: str) -> str:
    """Normalize a URL by stripping fragments and trailing slashes on non-root paths."""
    clean_url, _ = urldefrag(url.strip())
    parsed = urlparse(clean_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    normalized = parsed._replace(
        scheme=parsed.scheme.lower(),
        netloc=parsed.netloc.lower(),
        path=path,
        fragment="",
    ).geturl()
    return normalized


def extract_page_data(html: str, base_url: str) -> ExtractedPage:
    """Extract non-overlapping title, headings, body text, and outgoing HTTP(S) links."""
    soup = BeautifulSoup(html or "", "html.parser")

    # Extract outgoing links before stripping tags.
    links: List[str] = []
    seen_links = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "").strip()
        if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
            continue
        resolved = normalize_url(urljoin(base_url, href))
        if resolved and resolved not in seen_links and resolved != normalize_url(base_url):
            seen_links.add(resolved)
            links.append(resolved)

    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()

    title = _clean_whitespace(soup.title.get_text(" ", strip=True)) if soup.title else ""

    heading_parts: List[str] = []
    for h_tag in soup.find_all(HEADING_TAGS):
        text = _clean_whitespace(h_tag.get_text(" ", strip=True))
        if text:
            heading_parts.append(text)
    headings = " | ".join(heading_parts)

    # Remove title and headings before collecting body text so zones remain distinct.
    if soup.title:
        soup.title.decompose()
    for h_tag in soup.find_all(HEADING_TAGS):
        h_tag.decompose()

    body_root = soup.body if soup.body else soup
    body = _clean_whitespace(body_root.get_text(" ", strip=True))

    return ExtractedPage(
        url=normalize_url(base_url) or base_url,
        title=title,
        headings=headings,
        body=body,
        links=links,
    )

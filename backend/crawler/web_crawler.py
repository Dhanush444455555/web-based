"""Breadth-first web crawler for collecting webpages and their hyperlink graph."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from backend.crawler.page_extractor import ExtractedPage, extract_page_data, normalize_url

Fetcher = Callable[[str], str]


@dataclass
class CrawlBatchResult:
    """Summary of pages fetched and errors encountered during a crawl run."""

    pages: List[ExtractedPage] = field(default_factory=list)
    failed_urls: Dict[str, str] = field(default_factory=dict)


def _default_http_fetcher(url: str, timeout: float = 10.0) -> str:
    """Fetch raw HTML from an HTTP(S) URL if the response is HTML."""
    headers = {"User-Agent": "IIR-WebPageRankingBot/1.0 (+educational-search-engine)"}
    with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
        response = client.get(url)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").lower()
        if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
            raise ValueError(f"Unsupported content-type: {content_type or 'unknown'}")
        return response.text


class WebCrawler:
    """Breadth-first web crawler that respects depth, page limits, and domain scope."""

    def __init__(self, fetcher: Optional[Fetcher] = None) -> None:
        self._fetcher = fetcher or _default_http_fetcher

    def crawl(
        self,
        seed_urls: List[str],
        max_pages: int = 15,
        max_depth: int = 1,
        same_domain_only: bool = True,
    ) -> CrawlBatchResult:
        """Crawl starting from seed_urls using BFS and return extracted pages."""
        result = CrawlBatchResult()
        queue: deque[Tuple[str, int]] = deque()
        visited = set()
        seed_domains = set()

        for raw_url in seed_urls:
            norm = normalize_url(raw_url)
            if not norm:
                result.failed_urls[raw_url] = "Invalid HTTP/HTTPS URL"
                continue
            if norm not in visited:
                visited.add(norm)
                seed_domains.add(urlparse(norm).netloc)
                queue.append((norm, 0))

        while queue and len(result.pages) < max_pages:
            current_url, depth = queue.popleft()
            try:
                html = self._fetcher(current_url)
                extracted = extract_page_data(html, current_url)
                result.pages.append(extracted)
            except Exception as exc:
                result.failed_urls[current_url] = str(exc)
                continue

            if depth >= max_depth:
                continue

            for link in extracted.links:
                if link in visited:
                    continue
                if same_domain_only and urlparse(link).netloc not in seed_domains:
                    continue
                visited.add(link)
                queue.append((link, depth + 1))

        return result

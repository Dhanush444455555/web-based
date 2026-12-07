"""Crawl service coordinating web crawling, database storage, and PageRank updates."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from backend.crawler.web_crawler import Fetcher, WebCrawler
from backend.database import (
    DEFAULT_DB_PATH,
    DEFAULT_SAMPLE_PATH,
    get_page_summaries,
    init_db,
    load_sample_dataset,
    replace_outlinks,
    upsert_page,
)
from backend.models import CrawlRequest, CrawlResponse, PageData
from backend.services.ranking_service import recompute_pagerank


def crawl_and_index(
    request: CrawlRequest,
    db_path: Path = DEFAULT_DB_PATH,
    fetcher: Optional[Fetcher] = None,
) -> CrawlResponse:
    """Crawl seed URLs, store extracted zones and links in SQLite, and recompute PageRank."""
    init_db(db_path)
    crawler = WebCrawler(fetcher=fetcher)
    batch = crawler.crawl(
        seed_urls=request.urls,
        max_pages=request.max_pages,
        max_depth=request.max_depth,
        same_domain_only=request.same_domain_only,
    )

    for extracted in batch.pages:
        page = PageData(
            url=extracted.url,
            title=extracted.title,
            headings=extracted.headings,
            body=extracted.body,
        )
        upsert_page(page, db_path)
        replace_outlinks(extracted.url, extracted.links, db_path)

    if batch.pages:
        recompute_pagerank(db_path)

    summaries, total_links, _ = get_page_summaries(db_path)
    crawled_count = len(batch.pages)
    if crawled_count == 0 and batch.failed_urls:
        message = "Crawl completed with no pages stored; check failed URLs."
    else:
        message = f"Crawled {crawled_count} page(s) and updated PageRank scores."

    return CrawlResponse(
        crawled_count=crawled_count,
        failed_urls=batch.failed_urls,
        total_pages_in_db=len(summaries),
        total_links_in_db=total_links,
        pages=summaries,
        message=message,
    )


def load_sample_and_rank(
    db_path: Path = DEFAULT_DB_PATH,
    sample_path: Path = DEFAULT_SAMPLE_PATH,
    replace_existing: bool = True,
) -> dict:
    """Load the interconnected sample webpage dataset and compute PageRank scores."""
    loaded_pages, total_links = load_sample_dataset(
        sample_path=sample_path,
        db_path=db_path,
        replace_existing=replace_existing,
    )
    pr_info = recompute_pagerank(db_path)
    return {
        "loaded_pages": loaded_pages,
        "total_links": total_links,
        "iterations": pr_info.iterations,
        "converged": pr_info.converged,
        "dangling_nodes": pr_info.dangling_nodes,
        "message": f"Loaded {loaded_pages} sample pages ({total_links} links) and computed PageRank in {pr_info.iterations} iterations.",
    }

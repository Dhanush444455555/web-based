"""Data models and API schemas for the Web Page Ranking search engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


@dataclass
class PageData:
    """Internal representation of an indexed webpage."""

    url: str
    title: str
    headings: str
    body: str
    pagerank_score: float = 0.0
    crawled_at: str = ""
    id: Optional[int] = None
    outlinks: List[str] = field(default_factory=list)


class RankingConfig(BaseModel):
    """Configurable weights and parameters for the three textbook algorithms."""

    title_weight: float = Field(default=0.5, ge=0.0, description="Weight for the title zone (Ch. 6.1.1)")
    headings_weight: float = Field(default=0.3, ge=0.0, description="Weight for the headings zone (Ch. 6.1.1)")
    body_weight: float = Field(default=0.2, ge=0.0, description="Weight for the body zone (Ch. 6.1.1)")
    zone_weight: float = Field(default=0.4, ge=0.0, description="Weight of Weighted Zone Score in Text Relevance")
    tfidf_weight: float = Field(default=0.6, ge=0.0, description="Weight of Normalized TF-IDF in Text Relevance")
    text_relevance_weight: float = Field(default=0.7, ge=0.0, description="Weight of Text Relevance in Final Score")
    pagerank_weight: float = Field(default=0.3, ge=0.0, description="Weight of Normalized PageRank in Final Score")
    teleportation_prob: float = Field(
        default=0.1,
        gt=0.0,
        lt=1.0,
        description="PageRank teleportation probability alpha (Ch. 21.2)",
    )


class CrawlRequest(BaseModel):
    """Request payload for crawling one or more seed URLs."""

    urls: List[str] = Field(..., min_length=1, description="Seed URLs to crawl")
    max_pages: int = Field(default=15, ge=1, le=100, description="Maximum number of pages to crawl")
    max_depth: int = Field(default=1, ge=0, le=5, description="Maximum BFS link depth from seed URLs")
    same_domain_only: bool = Field(default=True, description="Restrict BFS links to seed domains")


class PageSummary(BaseModel):
    """Summary metadata for a stored webpage."""

    id: int
    url: str
    title: str
    headings: str
    snippet: str
    pagerank_score: float
    inlink_count: int = 0
    outlink_count: int = 0
    crawled_at: str


class CrawlResponse(BaseModel):
    """Response returned after running the crawler."""

    crawled_count: int
    failed_urls: Dict[str, str]
    total_pages_in_db: int
    total_links_in_db: int
    pages: List[PageSummary]
    message: str


class SearchResultItem(BaseModel):
    """Single search result showing individual and combined textbook algorithm scores."""

    url: str
    title: str
    headings: str
    snippet: str
    matched_terms: List[str]
    matched_zones: Dict[str, List[str]]
    zone_score: float
    tfidf_score: float
    normalized_tfidf_score: float
    text_relevance_score: float
    pagerank_score: float
    normalized_pagerank_score: float
    final_score: float


class SearchResponse(BaseModel):
    """Search API response containing query metadata, active weights, and ranked results."""

    query: str
    query_terms: List[str]
    total_results: int
    total_indexed_pages: int
    config: RankingConfig
    results: List[SearchResultItem]


class RecomputeResponse(BaseModel):
    """Response returned after recomputing PageRank across the link graph."""

    total_pages: int
    total_edges: int
    dangling_nodes: int
    iterations: int
    converged: bool
    teleportation_prob: float
    top_pages: List[PageSummary]


class LinkEdge(BaseModel):
    """Directed hyperlink edge between two webpages."""

    source_url: str
    source_title: str
    target_url: str
    target_title: str = ""


class PageLinkRef(BaseModel):
    """Reference to a linked page in the graph."""

    url: str
    title: str
    indexed: bool = True


class TextbookSectionSchema(BaseModel):
    """Structured textbook section for reader rendering."""

    heading: str
    content: str
    formula: Optional[str] = None


class PageDetailResponse(BaseModel):
    """Full stored webpage content, graph links, and textbook chapter material."""

    id: int
    url: str
    title: str
    headings: str
    body: str
    pagerank_score: float
    crawled_at: str
    inlinks: List[PageLinkRef] = Field(default_factory=list)
    outlinks: List[PageLinkRef] = Field(default_factory=list)
    textbook_chapter: Optional[str] = None
    textbook_reference_url: Optional[str] = None
    textbook_sections: List[TextbookSectionSchema] = Field(default_factory=list)


class StatsResponse(BaseModel):
    """Overview statistics for the admin dashboard."""

    total_pages: int
    total_links: int
    dangling_nodes: int
    config: RankingConfig
    pages: List[PageSummary]
    edges: List[LinkEdge] = Field(default_factory=list)
    dangling_urls: List[str] = Field(default_factory=list)

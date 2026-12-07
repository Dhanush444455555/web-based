"""Search engine orchestrating Weighted Zone Scoring, TF-IDF, and PageRank."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional

from backend.algorithms.pagerank import PageRankCalculator
from backend.algorithms.tfidf import TfIdfScorer
from backend.algorithms.weighted_zone import WeightedZoneScorer, tokenize
from backend.database import DEFAULT_DB_PATH, get_all_pages, get_config
from backend.models import PageData, RankingConfig, SearchResponse, SearchResultItem


def _normalize_pair(first: float, second: float, default_first: float, default_second: float) -> tuple[float, float]:
    """Normalize two non-negative weights so they sum to 1.0."""
    total = first + second
    if total <= 0.0:
        return default_first, default_second
    return first / total, second / total


def _build_snippet(body: str, headings: str, query_terms: List[str], max_length: int = 220) -> str:
    """Create a contextual snippet centered around the first matched query term."""
    source = body.strip() or headings.strip()
    if not source:
        return ""
    if len(source) <= max_length:
        return source

    lower_source = source.lower()
    best_pos = -1
    for term in query_terms:
        match = re.search(rf"\b{re.escape(term)}\b", lower_source)
        if match:
            best_pos = match.start()
            break

    if best_pos == -1:
        return source[:max_length].rstrip() + "..."

    start = max(0, best_pos - 60)
    end = min(len(source), start + max_length)
    snippet = source[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(source):
        snippet = snippet + "..."
    return snippet


class SearchEngine:
    """Executes the two-stage textbook ranking pipeline over indexed webpages."""

    def __init__(self, pages: List[PageData], config: Optional[RankingConfig] = None) -> None:
        self.pages = pages
        self.pages_by_url: Dict[str, PageData] = {p.url: p for p in pages}
        self.config = config or RankingConfig()

        docs = [
            {
                "id": p.url,
                "url": p.url,
                "title": p.title,
                "headings": p.headings,
                "body": p.body,
            }
            for p in pages
        ]

        self.zone_scorer = WeightedZoneScorer(
            {
                "title": self.config.title_weight,
                "headings": self.config.headings_weight,
                "body": self.config.body_weight,
            }
        )
        self.zone_scorer.build_index(docs)

        self.tfidf_scorer = TfIdfScorer()
        self.tfidf_scorer.build_index(docs)

        raw_pr_scores = {p.url: p.pagerank_score for p in pages}
        self.normalized_pr_scores = PageRankCalculator.normalize_scores(raw_pr_scores)

    @classmethod
    def from_database(cls, db_path: Path = DEFAULT_DB_PATH) -> "SearchEngine":
        """Construct a SearchEngine instance loaded from SQLite pages and config."""
        pages = get_all_pages(db_path)
        config = get_config(db_path)
        return cls(pages=pages, config=config)

    def search(self, query: str) -> SearchResponse:
        """Rank matching webpages using Weighted Zone Scoring, TF-IDF, and PageRank."""
        query_terms = list(dict.fromkeys(tokenize(query)))
        if not query_terms or not self.pages:
            return SearchResponse(
                query=query,
                query_terms=query_terms,
                total_results=0,
                total_indexed_pages=len(self.pages),
                config=self.config,
                results=[],
            )

        zone_results = self.zone_scorer.score_query(query)
        tfidf_results = self.tfidf_scorer.score_query(query)

        # Only return pages where at least one query term matched.
        matching_urls = set(zone_results.keys()) | set(tfidf_results.keys())

        w_zone, w_tfidf = _normalize_pair(
            self.config.zone_weight, self.config.tfidf_weight, 0.4, 0.6
        )
        w_text, w_pr = _normalize_pair(
            self.config.text_relevance_weight, self.config.pagerank_weight, 0.7, 0.3
        )

        ranked_items: List[SearchResultItem] = []
        for url in matching_urls:
            page = self.pages_by_url.get(url)
            if not page:
                continue

            z_res = zone_results.get(url)
            t_res = tfidf_results.get(url)

            zone_score = z_res.score if z_res else 0.0
            tfidf_raw = t_res.raw_score if t_res else 0.0
            tfidf_norm = t_res.normalized_score if t_res else 0.0
            matched_zones = z_res.matched_zones if z_res else {"title": [], "headings": [], "body": []}
            matched_terms = sorted({term for terms in matched_zones.values() for term in terms})

            text_relevance = (w_zone * zone_score) + (w_tfidf * tfidf_norm)
            pr_raw = page.pagerank_score
            pr_norm = self.normalized_pr_scores.get(url, 0.0)
            final_score = (w_text * text_relevance) + (w_pr * pr_norm)

            ranked_items.append(
                SearchResultItem(
                    url=page.url,
                    title=page.title or page.url,
                    headings=page.headings,
                    snippet=_build_snippet(page.body, page.headings, query_terms),
                    matched_terms=matched_terms,
                    matched_zones=matched_zones,
                    zone_score=round(zone_score, 6),
                    tfidf_score=round(tfidf_raw, 6),
                    normalized_tfidf_score=round(tfidf_norm, 6),
                    text_relevance_score=round(text_relevance, 6),
                    pagerank_score=round(pr_raw, 6),
                    normalized_pagerank_score=round(pr_norm, 6),
                    final_score=round(final_score, 6),
                )
            )

        ranked_items.sort(
            key=lambda item: (-item.final_score, -item.text_relevance_score, item.url)
        )

        return SearchResponse(
            query=query,
            query_terms=query_terms,
            total_results=len(ranked_items),
            total_indexed_pages=len(self.pages),
            config=self.config,
            results=ranked_items,
        )

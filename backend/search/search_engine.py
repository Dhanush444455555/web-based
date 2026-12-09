"""Search engine orchestrating strictly two algorithms: TF-IDF and PageRank."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional

from backend.algorithms.pagerank import PageRankCalculator
from backend.algorithms.tfidf import TfIdfScorer, tokenize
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


def _extract_matched_zones(page: PageData, query_terms: List[str]) -> Dict[str, List[str]]:
    """Identify which document fields contain each query term for result highlights."""
    title_terms = set(tokenize(page.title))
    headings_terms = set(tokenize(page.headings))
    body_terms = set(tokenize(page.body))
    return {
        "title": [t for t in query_terms if t in title_terms],
        "headings": [t for t in query_terms if t in headings_terms],
        "body": [t for t in query_terms if t in body_terms],
    }


class SearchEngine:
    """Executes the two-algorithm ranking pipeline (TF-IDF + PageRank) over indexed webpages."""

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
        """Rank matching webpages using TF-IDF relevance and PageRank trust scores."""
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

        tfidf_results = self.tfidf_scorer.score_query(query)
        w_text, w_pr = _normalize_pair(
            self.config.text_relevance_weight, self.config.pagerank_weight, 0.6, 0.4
        )

        ranked_items: List[SearchResultItem] = []
        for url, t_res in tfidf_results.items():
            page = self.pages_by_url.get(url)
            if not page:
                continue

            tfidf_raw = t_res.raw_score
            tfidf_norm = t_res.normalized_score
            matched_zones = _extract_matched_zones(page, query_terms)
            matched_terms = sorted({term for terms in matched_zones.values() for term in terms})

            pr_raw = page.pagerank_score
            pr_norm = self.normalized_pr_scores.get(url, 0.0)
            final_score = (w_text * tfidf_norm) + (w_pr * pr_norm)

            ranked_items.append(
                SearchResultItem(
                    url=page.url,
                    title=page.title or page.url,
                    headings=page.headings,
                    snippet=_build_snippet(page.body, page.headings, query_terms),
                    matched_terms=matched_terms,
                    matched_zones=matched_zones,
                    tfidf_score=round(tfidf_raw, 6),
                    normalized_tfidf_score=round(tfidf_norm, 6),
                    pagerank_score=round(pr_raw, 6),
                    normalized_pagerank_score=round(pr_norm, 6),
                    final_score=round(final_score, 6),
                )
            )

        ranked_items.sort(
            key=lambda item: (-item.final_score, -item.normalized_tfidf_score, item.url)
        )

        return SearchResponse(
            query=query,
            query_terms=query_terms,
            total_results=len(ranked_items),
            total_indexed_pages=len(self.pages),
            config=self.config,
            results=ranked_items,
        )

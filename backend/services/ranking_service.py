"""Ranking service managing PageRank recomputation and weight configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from backend.algorithms.pagerank import PageRankCalculator
from backend.database import (
    DEFAULT_DB_PATH,
    get_all_links,
    get_all_pages,
    get_config,
    get_page_summaries,
    save_config,
    update_pagerank_scores,
)
from backend.models import RankingConfig, RecomputeResponse


def recompute_pagerank(
    db_path: Path = DEFAULT_DB_PATH,
    teleportation_prob: Optional[float] = None,
    max_iterations: int = 100,
    tolerance: float = 1e-8,
) -> RecomputeResponse:
    """Compute PageRank across the stored link graph and persist scores to SQLite."""
    config = get_config(db_path)
    alpha = teleportation_prob if teleportation_prob is not None else config.teleportation_prob

    pages = get_all_pages(db_path)
    links = get_all_links(db_path)
    nodes = [page.url for page in pages]

    calculator = PageRankCalculator(
        teleportation_prob=alpha,
        tolerance=tolerance,
        max_iterations=max_iterations,
    )
    pr_result = calculator.compute(nodes=nodes, edges=links)
    update_pagerank_scores(pr_result.scores, db_path)

    summaries, _, _ = get_page_summaries(db_path)
    return RecomputeResponse(
        total_pages=len(nodes),
        total_edges=pr_result.total_edges,
        dangling_nodes=pr_result.dangling_nodes,
        iterations=pr_result.iterations,
        converged=pr_result.converged,
        teleportation_prob=alpha,
        top_pages=summaries[:10],
    )


def update_ranking_config(
    new_config: RankingConfig,
    db_path: Path = DEFAULT_DB_PATH,
) -> RankingConfig:
    """Validate and save ranking weights, recomputing PageRank if alpha changed."""
    if (new_config.title_weight + new_config.headings_weight + new_config.body_weight) <= 0:
        raise ValueError("At least one zone weight must be greater than zero.")
    if (new_config.zone_weight + new_config.tfidf_weight) <= 0:
        raise ValueError("Zone and TF-IDF combination weights must sum to more than zero.")
    if (new_config.text_relevance_weight + new_config.pagerank_weight) <= 0:
        raise ValueError("Text relevance and PageRank weights must sum to more than zero.")

    previous = get_config(db_path)
    saved = save_config(new_config, db_path)
    if abs(saved.teleportation_prob - previous.teleportation_prob) > 1e-9:
        recompute_pagerank(db_path, teleportation_prob=saved.teleportation_prob)
    return saved

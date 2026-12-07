"""Unit tests for Weighted Zone Scoring (IIR Chapter 6, Section 6.1.1, Page 112)."""

import pytest

from backend.algorithms.weighted_zone import (
    DEFAULT_ZONE_WEIGHTS,
    WeightedZoneScorer,
    normalize_zone_weights,
)


def _sample_docs():
    return [
        {
            "id": "doc_title",
            "title": "PageRank Algorithm Guide",
            "headings": "Overview",
            "body": "Links between pages determine graph authority.",
        },
        {
            "id": "doc_headings",
            "title": "Web Search Methods",
            "headings": "PageRank and Link Analysis",
            "body": "Graph algorithms rank web pages.",
        },
        {
            "id": "doc_body",
            "title": "Information Retrieval Notes",
            "headings": "Chapter Summary",
            "body": "The PageRank model uses random walks.",
        },
        {
            "id": "doc_all",
            "title": "PageRank Reference",
            "headings": "PageRank Equations",
            "body": "PageRank converges under teleportation.",
        },
    ]


def test_default_zone_weights_sum_to_one():
    weights = normalize_zone_weights(DEFAULT_ZONE_WEIGHTS)
    assert weights["title"] == pytest.approx(0.5)
    assert weights["headings"] == pytest.approx(0.3)
    assert weights["body"] == pytest.approx(0.2)
    assert sum(weights.values()) == pytest.approx(1.0)


def test_custom_zone_weights_are_normalized():
    weights = normalize_zone_weights({"title": 5.0, "headings": 3.0, "body": 2.0})
    assert weights["title"] == pytest.approx(0.5)
    assert weights["headings"] == pytest.approx(0.3)
    assert weights["body"] == pytest.approx(0.2)
    assert sum(weights.values()) == pytest.approx(1.0)


def test_invalid_zone_weights_raise_value_error():
    with pytest.raises(ValueError):
        normalize_zone_weights({"title": 0.0, "headings": 0.0, "body": 0.0})
    with pytest.raises(ValueError):
        normalize_zone_weights({"title": -0.1, "headings": 0.6, "body": 0.5})


def test_single_term_zone_scoring_matches_exact_weights():
    scorer = WeightedZoneScorer()
    scorer.build_index(_sample_docs())

    results = scorer.score_query("pagerank")
    assert set(results.keys()) == {"doc_title", "doc_headings", "doc_body", "doc_all"}
    assert results["doc_title"].score == pytest.approx(0.5)
    assert results["doc_headings"].score == pytest.approx(0.3)
    assert results["doc_body"].score == pytest.approx(0.2)
    assert results["doc_all"].score == pytest.approx(1.0)


def test_multi_term_zone_scoring():
    scorer = WeightedZoneScorer()
    scorer.build_index(_sample_docs())

    # Query: "pagerank algorithm" (2 unique terms)
    # doc_title has both in title -> title zone s = 1.0 * 0.5 = 0.5
    # doc_headings has 1 in headings ("pagerank"), 1 in body ("algorithms" != "algorithm") -> 0.5 * 0.3 = 0.15
    results = scorer.score_query("pagerank algorithm")
    assert results["doc_title"].score == pytest.approx(0.5)
    assert results["doc_headings"].score == pytest.approx(0.15)
    # doc_all has "pagerank" in all 3 zones (0.5*0.5 + 0.3*0.5 + 0.2*0.5 = 0.5)
    assert results["doc_all"].score == pytest.approx(0.5)
    assert results["doc_all"].score > results["doc_headings"].score


def test_non_matching_query_returns_empty():
    scorer = WeightedZoneScorer()
    scorer.build_index(_sample_docs())
    assert scorer.score_query("quantum") == {}

"""Unit tests for TF-IDF Scoring (IIR Chapter 6, Sections 6.2.1–6.2.2, Pages 117–119)."""

import math

import pytest

from backend.algorithms.tfidf import TfIdfScorer


def _sample_docs():
    return [
        {
            "id": "d1",
            "title": "Search Engine",
            "headings": "TF-IDF",
            "body": "search engine ranking ranking ranking",
        },
        {
            "id": "d2",
            "title": "Web Crawler",
            "headings": "Indexing",
            "body": "crawler discovers web pages for search",
        },
        {
            "id": "d3",
            "title": "Database Storage",
            "headings": "SQLite",
            "body": "sqlite stores relational tables and rows",
        },
        {
            "id": "d4",
            "title": "Graph Theory",
            "headings": "Markov",
            "body": "directed graph edges and stationary vectors",
        },
    ]


def test_tf_idf_and_tfidf_calculations():
    scorer = TfIdfScorer()
    scorer.build_index(_sample_docs())

    # "ranking" appears 3 times in d1 and in only 1 of 4 documents -> idf = log10(4 / 1)
    assert scorer.compute_tf("ranking", "d1") == 3
    assert scorer.compute_tf("ranking", "d2") == 0
    assert scorer.compute_idf("ranking") == pytest.approx(math.log10(4 / 1))
    assert scorer.compute_tfidf("ranking", "d1") == pytest.approx(3 * math.log10(4 / 1))

    # "search" appears in 2 of 4 documents (d1, d2) -> idf = log10(4 / 2)
    assert scorer.compute_idf("search") == pytest.approx(math.log10(4 / 2))


def test_rare_term_receives_higher_idf_than_common_term():
    scorer = TfIdfScorer()
    scorer.build_index(_sample_docs())

    assert scorer.compute_idf("ranking") > scorer.compute_idf("search")


def test_multi_term_query_and_score_normalization():
    scorer = TfIdfScorer()
    scorer.build_index(_sample_docs())

    results = scorer.score_query("search ranking")
    assert set(results.keys()) == {"d1", "d2"}

    # d1 matches "search" (tf=2: title + body) and "ranking" (tf=3), d2 matches only "search" (tf=1)
    expected_d1 = 2 * math.log10(4 / 2) + 3 * math.log10(4 / 1)
    expected_d2 = math.log10(4 / 2)
    assert results["d1"].raw_score == pytest.approx(expected_d1)
    assert results["d2"].raw_score == pytest.approx(expected_d2)

    # Normalized scores must be in [0, 1] with top document equal to 1.0
    assert results["d1"].normalized_score == pytest.approx(1.0)
    assert results["d2"].normalized_score == pytest.approx(expected_d2 / expected_d1)
    assert 0.0 < results["d2"].normalized_score < 1.0


def test_unseen_query_returns_empty():
    scorer = TfIdfScorer()
    scorer.build_index(_sample_docs())
    assert scorer.score_query("nonexistent") == {}

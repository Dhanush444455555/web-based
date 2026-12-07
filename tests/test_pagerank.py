"""Unit tests for PageRank (IIR Chapter 21, Section 21.2, Pages 464–470)."""

import pytest

from backend.algorithms.pagerank import PageRankCalculator


def test_pagerank_probabilities_sum_to_one_and_converge():
    nodes = ["A", "B", "C", "D"]
    edges = [
        ("A", "B"),
        ("A", "C"),
        ("B", "C"),
        ("C", "A"),
        ("D", "C"),
    ]

    calc = PageRankCalculator(teleportation_prob=0.1, tolerance=1e-10, max_iterations=200)
    result = calc.compute(nodes, edges)

    assert result.converged is True
    assert result.dangling_nodes == 0
    assert sum(result.scores.values()) == pytest.approx(1.0, abs=1e-7)
    # C has incoming links from A, B, and D so it should hold the highest PageRank.
    assert result.scores["C"] > result.scores["A"] > result.scores["D"]


def test_pagerank_handles_dangling_nodes_without_probability_leak():
    nodes = ["hub", "page1", "dangling_leaf"]
    edges = [
        ("hub", "page1"),
        ("hub", "dangling_leaf"),
        ("page1", "hub"),
        # dangling_leaf has 0 outgoing links
    ]

    calc = PageRankCalculator(teleportation_prob=0.1, tolerance=1e-9, max_iterations=200)
    result = calc.compute(nodes, edges)

    assert result.converged is True
    assert result.dangling_nodes == 1
    assert sum(result.scores.values()) == pytest.approx(1.0, abs=1e-7)
    for score in result.scores.values():
        assert score > 0.0


def test_pagerank_matches_exact_single_step_formula():
    # Two nodes A -> B, B is dangling, alpha = 0.1
    # r^(0) = [0.5, 0.5]
    # dangling_mass = 0.5
    # base = 0.1/2 + 0.9*(0.5/2) = 0.05 + 0.225 = 0.275
    # r^(1)(A) = 0.275
    # r^(1)(B) = 0.275 + 0.9*(0.5/1) = 0.725
    calc = PageRankCalculator(teleportation_prob=0.1, tolerance=1e-12, max_iterations=1)
    result = calc.compute(["A", "B"], [("A", "B")])

    assert result.iterations == 1
    assert result.scores["A"] == pytest.approx(0.275)
    assert result.scores["B"] == pytest.approx(0.725)


def test_pagerank_ignores_self_loops_and_duplicate_edges():
    calc = PageRankCalculator(teleportation_prob=0.1)
    r1 = calc.compute(["A", "B"], [("A", "B"), ("B", "A")])
    r2 = calc.compute(["A", "B"], [("A", "B"), ("A", "B"), ("A", "A"), ("B", "A"), ("B", "ext")])

    assert r1.total_edges == 2
    assert r2.total_edges == 2
    assert r1.scores["A"] == pytest.approx(r2.scores["A"], abs=1e-7)
    assert r1.scores["B"] == pytest.approx(r2.scores["B"], abs=1e-7)


def test_pagerank_normalization_and_validation():
    normalized = PageRankCalculator.normalize_scores({"A": 0.2, "B": 0.5, "C": 0.3})
    assert normalized["B"] == pytest.approx(1.0)
    assert normalized["A"] == pytest.approx(0.4)
    assert normalized["C"] == pytest.approx(0.6)

    with pytest.raises(ValueError):
        PageRankCalculator(teleportation_prob=0.0)
    with pytest.raises(ValueError):
        PageRankCalculator(teleportation_prob=1.0)

"""PageRank Link Analysis (Manning, Raghavan, Schütze — Chapter 21, Section 21.2, Pages 464–470)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Set, Tuple


@dataclass
class PageRankResult:
    """Output of iterative PageRank computation across a directed web graph."""

    scores: Dict[str, float]
    iterations: int
    converged: bool
    dangling_nodes: int
    total_edges: int


class PageRankCalculator:
    """Iterative PageRank calculator with teleportation and dangling-node handling (IIR Ch. 21.2)."""

    def __init__(
        self,
        teleportation_prob: float = 0.1,
        tolerance: float = 1e-8,
        max_iterations: int = 100,
    ) -> None:
        if not (0.0 < teleportation_prob < 1.0):
            raise ValueError(f"teleportation_prob must be in (0, 1), got {teleportation_prob}.")
        if tolerance <= 0.0:
            raise ValueError(f"tolerance must be positive, got {tolerance}.")
        if max_iterations < 1:
            raise ValueError(f"max_iterations must be at least 1, got {max_iterations}.")

        self.teleportation_prob = float(teleportation_prob)
        self.tolerance = float(tolerance)
        self.max_iterations = int(max_iterations)

    def compute(
        self,
        nodes: Iterable[str],
        edges: Iterable[Tuple[str, str]],
    ) -> PageRankResult:
        """Compute steady-state PageRank probabilities via power iteration.

        Args:
            nodes: Collection of webpage identifiers (URLs) forming graph vertices V.
            edges: Collection of directed hyperlinks (source_url, target_url).
                   Duplicate edges and self-loops are ignored, and links pointing outside V
                   are excluded so the transition matrix stays closed over indexed pages.
        """
        node_list: List[str] = list(dict.fromkeys(nodes))
        n = len(node_list)
        if n == 0:
            return PageRankResult(
                scores={},
                iterations=0,
                converged=True,
                dangling_nodes=0,
                total_edges=0,
            )

        node_set: Set[str] = set(node_list)
        outlinks: Dict[str, Set[str]] = {node: set() for node in node_list}
        inlinks: Dict[str, List[str]] = {node: [] for node in node_list}

        for src, dst in edges:
            if src in node_set and dst in node_set and src != dst:
                if dst not in outlinks[src]:
                    outlinks[src].add(dst)
                    inlinks[dst].append(src)

        out_degree: Dict[str, int] = {node: len(targets) for node, targets in outlinks.items()}
        dangling: List[str] = [node for node in node_list if out_degree[node] == 0]
        total_edges = sum(out_degree.values())

        alpha = self.teleportation_prob
        damping = 1.0 - alpha

        # Initialize uniform rank distribution r^(0)(v) = 1 / N.
        ranks: Dict[str, float] = {node: 1.0 / n for node in node_list}
        converged = False
        iterations = 0

        for iteration in range(1, self.max_iterations + 1):
            iterations = iteration
            dangling_mass = sum(ranks[node] for node in dangling)
            base_prob = (alpha / n) + damping * (dangling_mass / n)

            new_ranks: Dict[str, float] = {}
            diff = 0.0
            for node in node_list:
                link_sum = sum(ranks[src] / out_degree[src] for src in inlinks[node])
                new_val = base_prob + damping * link_sum
                new_ranks[node] = new_val
                diff += abs(new_val - ranks[node])

            ranks = new_ranks
            if diff < self.tolerance:
                converged = True
                break

        return PageRankResult(
            scores=ranks,
            iterations=iterations,
            converged=converged,
            dangling_nodes=len(dangling),
            total_edges=total_edges,
        )

    @staticmethod
    def normalize_scores(scores: Dict[str, float]) -> Dict[str, float]:
        """Normalize PageRank scores into [0, 1] by dividing by the maximum score."""
        if not scores:
            return {}
        max_score = max(scores.values())
        if max_score <= 0.0:
            return {node: 0.0 for node in scores}
        return {node: score / max_score for node, score in scores.items()}

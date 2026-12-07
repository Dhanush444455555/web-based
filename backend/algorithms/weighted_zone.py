"""Weighted Zone Scoring (Manning, Raghavan, Schütze — Chapter 6, Section 6.1.1, Page 112)."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Set

ZONES = ("title", "headings", "body")
DEFAULT_ZONE_WEIGHTS: Dict[str, float] = {
    "title": 0.5,
    "headings": 0.3,
    "body": 0.2,
}


def tokenize(text: str) -> List[str]:
    """Tokenize text into lowercase alphanumeric terms."""
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def normalize_zone_weights(weights: Dict[str, float]) -> Dict[str, float]:
    """Normalize zone weights (g_1 + ... + g_l = 1) per IIR Section 6.1.1."""
    cleaned: Dict[str, float] = {}
    for zone in ZONES:
        value = float(weights.get(zone, 0.0))
        if value < 0.0:
            raise ValueError(f"Zone weight for '{zone}' must be non-negative, got {value}.")
        cleaned[zone] = value

    total = sum(cleaned.values())
    if total <= 0.0:
        raise ValueError("Sum of zone weights must be greater than zero.")

    return {zone: cleaned[zone] / total for zone in ZONES}


@dataclass
class ZoneMatchResult:
    """Weighted zone score and per-zone matched query terms for a single document."""

    doc_id: str
    score: float
    zone_scores: Dict[str, float]
    matched_zones: Dict[str, List[str]]


class WeightedZoneScorer:
    """Inverted zone-index and Weighted Zone Scorer (IIR Ch. 6, Sec. 6.1.1, p. 112)."""

    def __init__(self, weights: Dict[str, float] | None = None) -> None:
        self.weights: Dict[str, float] = normalize_zone_weights(weights or DEFAULT_ZONE_WEIGHTS)
        # zone -> term -> set of doc_ids
        self.zone_index: Dict[str, Dict[str, Set[str]]] = {zone: defaultdict(set) for zone in ZONES}
        self.doc_ids: Set[str] = set()

    def build_index(self, documents: Iterable[Dict[str, str]]) -> None:
        """Build searchable inverted indexes for title, headings, and body zones.

        Each document mapping must contain 'id' (or 'url'), 'title', 'headings', and 'body'.
        """
        self.zone_index = {zone: defaultdict(set) for zone in ZONES}
        self.doc_ids = set()

        for doc in documents:
            doc_id = str(doc.get("id") or doc.get("url") or "")
            if not doc_id:
                continue
            self.doc_ids.add(doc_id)
            for zone in ZONES:
                for term in set(tokenize(doc.get(zone, ""))):
                    self.zone_index[zone][term].add(doc_id)

    def score_document(self, doc_id: str, query_terms: List[str]) -> ZoneMatchResult:
        """Compute weighted zone score sum_i (g_i * s_i) for a document and query terms.

        For a single query term, s_i is strictly 1 if the term appears in zone i else 0.
        For multiple query terms, s_i is the fraction of unique query terms found in zone i,
        keeping s_i in [0, 1] and the total weighted score in [0, 1].
        """
        unique_terms = list(dict.fromkeys(query_terms))
        if not unique_terms or doc_id not in self.doc_ids:
            return ZoneMatchResult(
                doc_id=doc_id,
                score=0.0,
                zone_scores={zone: 0.0 for zone in ZONES},
                matched_zones={zone: [] for zone in ZONES},
            )

        zone_scores: Dict[str, float] = {}
        matched_zones: Dict[str, List[str]] = {}
        total_score = 0.0

        for zone in ZONES:
            matched = [term for term in unique_terms if doc_id in self.zone_index[zone].get(term, ())]
            s_i = len(matched) / len(unique_terms)
            zone_scores[zone] = s_i
            matched_zones[zone] = matched
            total_score += self.weights[zone] * s_i

        return ZoneMatchResult(
            doc_id=doc_id,
            score=total_score,
            zone_scores=zone_scores,
            matched_zones=matched_zones,
        )

    def score_query(self, query: str) -> Dict[str, ZoneMatchResult]:
        """Score all indexed documents that match at least one query term in any zone."""
        query_terms = list(dict.fromkeys(tokenize(query)))
        if not query_terms:
            return {}

        candidate_docs: Set[str] = set()
        for term in query_terms:
            for zone in ZONES:
                candidate_docs.update(self.zone_index[zone].get(term, set()))

        results: Dict[str, ZoneMatchResult] = {}
        for doc_id in candidate_docs:
            res = self.score_document(doc_id, query_terms)
            if res.score > 0.0:
                results[doc_id] = res
        return results

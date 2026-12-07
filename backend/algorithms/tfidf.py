"""TF-IDF Scoring (Manning, Raghavan, Schütze — Chapter 6, Sections 6.2.1 and 6.2.2, Pages 117–119)."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Set


def tokenize(text: str) -> List[str]:
    """Tokenize text into lowercase alphanumeric terms."""
    return re.findall(r"[a-z0-9]+", (text or "").lower())


@dataclass
class TfIdfResult:
    """Raw and normalized TF-IDF score for a document on a query."""

    doc_id: str
    raw_score: float
    normalized_score: float


class TfIdfScorer:
    """TF-IDF weighting and query relevance scorer (IIR Ch. 6, Sec. 6.2.1–6.2.2, pp. 117–119)."""

    def __init__(self) -> None:
        self.num_docs: int = 0
        # doc_id -> term -> raw term frequency tf_{t, d}
        self.doc_term_freqs: Dict[str, Counter[str]] = {}
        # term -> document frequency df_t
        self.doc_freqs: Dict[str, int] = defaultdict(int)
        # term -> set of doc_ids containing term
        self.postings: Dict[str, Set[str]] = defaultdict(set)

    def build_index(self, documents: Iterable[Dict[str, str]]) -> None:
        """Index a collection of documents from combined title, headings, and body text.

        Each document mapping must contain 'id' (or 'url') and text fields ('title', 'headings', 'body')
        or a direct 'text' field.
        """
        self.doc_term_freqs = {}
        self.doc_freqs = defaultdict(int)
        self.postings = defaultdict(set)

        for doc in documents:
            doc_id = str(doc.get("id") or doc.get("url") or "")
            if not doc_id:
                continue
            combined_text = doc.get("text")
            if combined_text is None:
                combined_text = " ".join(
                    part for part in (doc.get("title", ""), doc.get("headings", ""), doc.get("body", "")) if part
                )
            tokens = tokenize(combined_text)
            counts = Counter(tokens)
            self.doc_term_freqs[doc_id] = counts
            for term in counts:
                self.doc_freqs[term] += 1
                self.postings[term].add(doc_id)

        self.num_docs = len(self.doc_term_freqs)

    def compute_tf(self, term: str, doc_id: str) -> int:
        """Return term frequency tf_{t,d}: number of occurrences of term in document (Sec. 6.2.1)."""
        counts = self.doc_term_freqs.get(doc_id)
        if not counts:
            return 0
        return int(counts.get(term.lower(), 0))

    def compute_idf(self, term: str) -> float:
        """Return inverse document frequency idf_t = log10(N / df_t) (Sec. 6.2.2, Eq. 6.7)."""
        df = self.doc_freqs.get(term.lower(), 0)
        if df <= 0 or self.num_docs <= 0:
            return 0.0
        # For a degenerate single-document corpus, return 1.0 so the lone page remains scorable.
        if self.num_docs == 1:
            return 1.0
        return math.log10(self.num_docs / df)

    def compute_tfidf(self, term: str, doc_id: str) -> float:
        """Compute tf-idf_{t,d} = tf_{t,d} * idf_t (Sec. 6.2.2, Eq. 6.8)."""
        tf = self.compute_tf(term, doc_id)
        if tf == 0:
            return 0.0
        return tf * self.compute_idf(term)

    def score_query(self, query: str) -> Dict[str, TfIdfResult]:
        """Compute raw and [0, 1]-normalized Score(q, d) = sum_{t in q} tf-idf_{t,d} (Eq. 6.9)."""
        query_terms = list(dict.fromkeys(tokenize(query)))
        if not query_terms or self.num_docs == 0:
            return {}

        candidate_docs: Set[str] = set()
        for term in query_terms:
            candidate_docs.update(self.postings.get(term, set()))

        if not candidate_docs:
            return {}

        raw_scores: Dict[str, float] = {}
        for doc_id in candidate_docs:
            score = sum(self.compute_tfidf(term, doc_id) for term in query_terms)
            raw_scores[doc_id] = score

        max_score = max(raw_scores.values(), default=0.0)
        results: Dict[str, TfIdfResult] = {}
        for doc_id, raw_score in raw_scores.items():
            norm_score = (raw_score / max_score) if max_score > 0.0 else 0.0
            results[doc_id] = TfIdfResult(
                doc_id=doc_id,
                raw_score=raw_score,
                normalized_score=norm_score,
            )
        return results

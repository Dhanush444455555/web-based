"""Structured textbook chapter content from Manning, Raghavan & Schütze (IIR) for sample pages."""

from __future__ import annotations

from typing import Dict, List, TypedDict


class TextbookSection(TypedDict, total=False):
    heading: str
    content: str
    formula: str


class TextbookEntry(TypedDict):
    chapter: str
    reference_url: str
    sections: List[TextbookSection]


STANFORD_IIR_URL = "https://nlp.stanford.edu/IR-book/"

TEXTBOOK_CONTENT: Dict[str, TextbookEntry] = {
    "https://ir-textbook.example.edu/information-retrieval": {
        "chapter": "Introduction to Information Retrieval · Overview (Ch. 1, Ch. 6 & Ch. 21)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "What Is Information Retrieval?",
                "content": (
                    "Information retrieval (IR) is finding material (usually documents) of an unstructured "
                    "nature (usually text) that satisfies an information need from within large collections "
                    "(usually stored on computers)."
                ),
            },
            {
                "heading": "From Boolean Matching to Ranked Web Search",
                "content": (
                    "Early retrieval systems returned unranked sets using Boolean queries over an inverted "
                    "index. Web search engines require ranked retrieval because queries match thousands of "
                    "documents. Modern ranking combines query-dependent text relevance (Weighted Zone "
                    "Scoring + TF-IDF) with query-independent link authority (PageRank)."
                ),
                "formula": "FinalScore(q, d) = w_text · TextRelevance(q, d) + w_pr · PageRank_norm(d)",
            },
        ],
    },
    "https://ir-textbook.example.edu/pagerank-algorithm": {
        "chapter": "Chapter 21, Section 21.2 · PageRank (pp. 464–470)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "The Random Surfer Model & Teleportation",
                "content": (
                    "PageRank models a random surfer traversing the web graph. At each step, with probability "
                    "(1 - α) the surfer follows a uniformly chosen outgoing hyperlink from the current page, "
                    "and with teleportation probability α (typically 0.1) jumps uniformly at random to any "
                    "of the N pages in the corpus. Teleportation guarantees the Markov chain is irreducible "
                    "and aperiodic, yielding a unique stationary distribution."
                ),
                "formula": "r(v) = α / N + (1 - α) · Σ_{u → v} r(u) / outdegree(u)",
            },
            {
                "heading": "Handling Dangling Nodes & Power Iteration",
                "content": (
                    "Pages with zero outgoing links (dangling nodes) would otherwise leak probability mass "
                    "from the Markov chain. In each iteration, total dangling mass D = Σ_{u: outdeg(u)=0} r(u) "
                    "is redistributed uniformly (D / N) across all N pages so Σ_v r(v) = 1. Iteration stops "
                    "when the L1 norm ||r^(k+1) - r^(k)||_1 drops below a convergence tolerance such as 10^-8."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/tfidf-weighting": {
        "chapter": "Chapter 6, Sections 6.2.1–6.2.2 · Term Frequency & IDF (pp. 117–119)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Term Frequency (tf) and Inverse Document Frequency (idf)",
                "content": (
                    "Term frequency tf_{t,d} counts how many times term t appears in document d. Because raw "
                    "term frequency alone overvalues common words such as 'the' or 'search', inverse document "
                    "frequency scales down frequent terms across the collection of N documents based on document "
                    "frequency df_t (the number of documents containing t)."
                ),
                "formula": "idf_t = log10(N / df_t)    |    tf-idf_{t,d} = tf_{t,d} × idf_t",
            },
            {
                "heading": "Multi-Term Query Scoring",
                "content": (
                    "For a multi-term query q, the document score sums tf-idf_{t,d} over all matching query "
                    "terms t ∈ q. Scores are normalized across matching documents (raw_score / max_score) "
                    "into [0, 1] before blending with Weighted Zone Scoring and PageRank."
                ),
                "formula": "Score(q, d) = Σ_{t ∈ q} tf-idf_{t,d}",
            },
        ],
    },
    "https://ir-textbook.example.edu/weighted-zone-scoring": {
        "chapter": "Chapter 6, Section 6.1.1 · Weighted Zone Scoring (p. 112)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Structured Document Zones",
                "content": (
                    "Webpages have structured zones with unequal importance: a match in the HTML <title> "
                    "or headings (<h1>–<h6>) is a stronger relevance signal than a match in body text. Each "
                    "zone i is assigned a weight g_i ≥ 0 normalized so that Σ_i g_i = 1 (for example: "
                    "title = 0.5, headings = 0.3, body = 0.2)."
                ),
                "formula": "ZoneScore(q, d) = Σ_{i=1}^{l} g_i · s_i   (where Σ g_i = 1, s_i ∈ [0, 1])",
            },
            {
                "heading": "Per-Zone Inverted Indexes",
                "content": (
                    "Separate inverted indexes map (zone, term) → postings list of document IDs. For a single "
                    "query term, s_i is 1 if the term occurs in zone i and 0 otherwise; for multi-term queries, "
                    "s_i equals the fraction of unique query terms matched in zone i."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/web-crawling": {
        "chapter": "Chapter 20, Sections 20.1–20.2 · Web Crawling & Frontier Architecture (pp. 443–453)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Crawl Frontier & Breadth-First Discovery",
                "content": (
                    "A web crawler starts from a set of seed URLs placed in a URL frontier queue. In each "
                    "step, it dequeues a URL, fetches the HTML document, parses out text zones and outgoing "
                    "hyperlinks, normalizes discovered URLs (stripping fragments, resolving relative paths), "
                    "and enqueues unseen URLs up to configured depth and page limits."
                ),
            },
            {
                "heading": "Politeness & Link Graph Extraction",
                "content": (
                    "Crawlers avoid revisiting already-seen URLs using a visited set and optionally restrict "
                    "traversal to the seed domains. Extracted zones feed the Weighted Zone and TF-IDF indexes, "
                    "while extracted edges (source_url → target_url) construct the directed graph for PageRank."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/search-architecture": {
        "chapter": "Chapter 7 & Chapter 21 · Complete Search Pipeline & Composite Ranking",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Two-Stage Score Combination",
                "content": (
                    "A complete search engine combines query-dependent text evidence with query-independent "
                    "link authority. First, Weighted Zone Scoring and normalized TF-IDF are blended into "
                    "Text Relevance. Second, Text Relevance is combined with normalized PageRank to produce "
                    "the Final Score used to sort candidate documents."
                ),
                "formula": (
                    "TextRelevance = 0.4 × Zone + 0.6 × TF-IDF_norm\n"
                    "FinalScore    = 0.7 × TextRelevance + 0.3 × PageRank_norm"
                ),
            },
            {
                "heading": "Candidate Filtering & Transparency",
                "content": (
                    "Only pages matching at least one query term are included in search results, preventing "
                    "high-PageRank but topically unrelated pages from polluting results. Each result exposes "
                    "all intermediate scores and matched zones for transparent inspection."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/link-analysis-hub": {
        "chapter": "Chapter 21, Sections 21.1–21.2 · Link Analysis & Web as a Graph (pp. 461–470)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Hyperlinks as Authority Citations",
                "content": (
                    "Just as academic citations signal influential papers, hyperlinks on the web convey "
                    "implicit endorsement from source page u to target page v. Link analysis turns the web's "
                    "directed graph structure into a static quality score independent of query terms."
                ),
            },
            {
                "heading": "Flow of Authority & Bow-Tie Structure",
                "content": (
                    "A link from an authoritative page carries more weight than a link from an obscure page, "
                    "and a page with many outgoing links splits its endorsement equally among its targets "
                    "(r(u) / outdegree(u)). Real web graphs contain strongly connected cores, in-components, "
                    "out-components (including dangling sinks), and disconnected tendrils."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/boolean-retrieval": {
        "chapter": "Chapter 1, Sections 1.1–1.3 · Boolean Retrieval & Inverted Index (pp. 3–13)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Dictionary and Postings Lists",
                "content": (
                    "An inverted index consists of a dictionary of normalized vocabulary terms and, for each "
                    "term, a sorted postings list of document IDs in which that term occurs. Storing term "
                    "frequencies alongside postings enables fast evaluation of both Boolean intersections "
                    "and ranked TF-IDF scoring."
                ),
            },
            {
                "heading": "From Exact Boolean Sets to Ranked Output",
                "content": (
                    "Boolean retrieval checks whether a document satisfies a logical expression (AND, OR, NOT) "
                    "and treats every matching document identically. Ranked retrieval extends the same "
                    "inverted index structure with zone membership and term weights so the most relevant "
                    "documents appear first."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/python-search-guide": {
        "chapter": "Implementation Guide · FastAPI, SQLite & BeautifulSoup IR Engine",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "HTML Zone Extraction with BeautifulSoup",
                "content": (
                    "Fetched HTML documents are parsed into clean <title>, headings (<h1>–<h6>), and visible "
                    "body text after stripping <script>, <style>, and <noscript> elements. Outgoing <a href> "
                    "links are resolved against the base URL."
                ),
            },
            {
                "heading": "Deterministic SQLite Persistence",
                "content": (
                    "Extracted pages, directed hyperlink edges, computed PageRank scores, and ranking weights "
                    "are stored in SQLite tables (pages, links, config), enabling reproducible searches "
                    "and interactive tuning from the Admin console."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/evaluation-metrics": {
        "chapter": "Chapter 8, Sections 8.1–8.4 · Evaluation in Information Retrieval (pp. 151–163)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Precision, Recall, and F-Measure",
                "content": (
                    "Precision is the fraction of retrieved documents that are relevant, while Recall is the "
                    "fraction of all relevant documents in the corpus that are retrieved. In ranked web "
                    "search, Precision@k and Mean Average Precision (MAP) evaluate how effectively relevant "
                    "documents are placed at the top of the list."
                ),
                "formula": "Precision = TP / (TP + FP)    |    Recall = TP / (TP + FN)",
            },
            {
                "heading": "Tuning Hybrid Ranking Weights",
                "content": (
                    "Inspecting per-document Zone Score, TF-IDF, Text Relevance, and PageRank helps "
                    "diagnose ranking failures—for instance, whether link authority is overpowering weak "
                    "text matches or whether title matches need higher weight."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/markov-chains-archive": {
        "chapter": "Chapter 21, Section 21.2.1 · Markov Chains & Stationary Distribution (pp. 465–468)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Stochastic Matrices & Ergodicity",
                "content": (
                    "A transition probability matrix P is row-stochastic if every entry is non-negative and "
                    "each row sums to 1. By the Perron–Frobenius theorem, a finite Markov chain that is both "
                    "irreducible (every state reachable from every other) and aperiodic converges to a unique "
                    "stationary distribution π satisfying π = πP."
                ),
                "formula": "P = (1 - α) · M + α · (1/N) · 11^T    |    π = πP",
            },
            {
                "heading": "Role as a Dangling Sink in the Sample Graph",
                "content": (
                    "In the sample web graph, this monograph has incoming links from PageRank pages but zero "
                    "outgoing links, demonstrating how a dangling node's probability mass is redistributed "
                    "uniformly to preserve stochasticity."
                ),
            },
        ],
    },
    "https://ir-textbook.example.edu/inverted-index-notes": {
        "chapter": "Chapter 2, Section 2.2 & Chapter 5 · Tokenization & Index Compression (pp. 22–34, 85–97)",
        "reference_url": STANFORD_IIR_URL,
        "sections": [
            {
                "heading": "Tokenization & Linguistic Normalization",
                "content": (
                    "Tokenization segments raw character streams into indexable tokens (alphanumeric terms) "
                    "and normalizes case so queries like 'PageRank' match 'pagerank'. Applying the exact "
                    "same tokenizer at index time and query time is critical for recall."
                ),
            },
            {
                "heading": "Dangling Node in the Sample Graph",
                "content": (
                    "In the sample corpus, this lecture note receives an incoming link from Boolean "
                    "Retrieval and has zero outgoing links, illustrating how dangling nodes participate in "
                    "PageRank convergence without losing total probability mass."
                ),
            },
        ],
    },
}


def get_textbook_entry(url: str) -> TextbookEntry | None:
    """Return textbook chapter metadata and full sections for a known textbook sample URL."""
    return TEXTBOOK_CONTENT.get(url)

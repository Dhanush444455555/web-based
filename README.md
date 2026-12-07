# Web Page Ranking Search Engine

A deterministic web search and ranking engine built with Python, FastAPI, SQLite, and vanilla HTML/CSS/JavaScript. It implements the three core Information Retrieval algorithms from **An Introduction to Information Retrieval** by **Christopher D. Manning, Prabhakar Raghavan, and Hinrich Schütze**.

---

## Textbook Algorithms Implemented

### 1. Weighted Zone Scoring (`backend/algorithms/weighted_zone.py`)
- **Textbook Reference:** Chapter 6, Section 6.1.1 (*Weighted zone scoring*), Page 112.
- **How it works:**
  - Every webpage is parsed into three distinct zones: `title`, `headings` (`h1`–`h6`), and `body`.
  - Separate inverted indexes are built for each zone (`zone -> term -> set of document IDs`).
  - Configurable zone weights default to `title = 0.5`, `headings = 0.3`, `body = 0.2`, and are normalized so that $\sum_i g_i = 1$.
  - For a single query term, each zone contributes $s_i \in \{0, 1\}$ depending on term presence; for multi-term queries, $s_i$ is the fraction of unique query terms matched in zone $i$. The final zone score is $\sum_{i} g_i \cdot s_i \in [0, 1]$.

### 2. TF-IDF (`backend/algorithms/tfidf.py`)
- **Textbook Reference:** Chapter 6, Sections 6.2.1 (*Term frequency and weighting*) and 6.2.2 (*Inverse document frequency*), Pages 117–119.
- **How it works:**
  - **Term Frequency ($\text{tf}_{t,d}$):** Counts the occurrences of term $t$ in document $d$ (combining title, headings, and body text).
  - **Inverse Document Frequency ($\text{idf}_t$):** Computed as $\log_{10}(N / \text{df}_t)$, where $N$ is the total number of indexed pages and $\text{df}_t$ is the number of pages containing term $t$.
  - **TF-IDF Weight:** $\text{tf-idf}_{t,d} = \text{tf}_{t,d} \times \text{idf}_t$.
  - **Multi-Term Query Relevance:** $\text{Score}(q, d) = \sum_{t \in q} \text{tf-idf}_{t,d}$, normalized to $[0, 1]$ across matching pages (`raw_score / max_score`) for fair combination.

### 3. PageRank (`backend/algorithms/pagerank.py`)
- **Textbook Reference:** Chapter 21, Section 21.2 (*PageRank*), Pages 464–470.
- **How it works:**
  - Webpages are modeled as graph vertices and hyperlinks as directed edges.
  - Uses iterative power computation with **teleportation probability $\alpha = 0.1$** (damping factor $1 - \alpha = 0.9$).
  - **Dangling Nodes:** Pages with zero outgoing links redistribute their probability mass uniformly across all $N$ pages in each iteration so the Markov transition matrix remains stochastic ($\sum_v r(v) = 1$).
  - Iteration continues until L1 convergence ($\sum_v |r^{(k+1)}(v) - r^{(k)}(v)| < 10^{-8}$) or `max_iterations` is reached.
  - Resulting PageRank probabilities are persisted in SQLite (`pages.pagerank_score`) and normalized to $[0, 1]$ (`score / max_score`) during search ranking.

---

## Combined Ranking Pipeline (`backend/search/search_engine.py`)

Only webpages matching at least one query term are returned, sorted by descending `Final Score`:

1. **Text Relevance Score:**
   $$\text{Text Relevance} = 0.4 \times \text{Zone Score} + 0.6 \times \text{Normalized TF-IDF Score}$$
2. **Final Score:**
   $$\text{Final Score} = 0.7 \times \text{Text Relevance} + 0.3 \times \text{Normalized PageRank Score}$$

All weights and the PageRank teleportation probability can be inspected and configured through the Admin UI (`/admin.html`) or `/api/config`.

---

## Project Structure

```text
Web-Page-Ranking/
├── backend/
│   ├── main.py                 # FastAPI server & static frontend routes
│   ├── database.py             # SQLite persistence (pages, links, config)
│   ├── models.py               # Dataclasses and Pydantic API schemas
│   ├── crawler/
│   │   ├── web_crawler.py      # BFS web crawler
│   │   └── page_extractor.py   # BeautifulSoup zone & link extractor
│   ├── algorithms/
│   │   ├── weighted_zone.py    # Ch. 6.1.1 Weighted Zone Scoring
│   │   ├── tfidf.py            # Ch. 6.2.1–6.2.2 TF-IDF
│   │   └── pagerank.py         # Ch. 21.2 PageRank
│   ├── search/
│   │   └── search_engine.py    # Combined ranking pipeline
│   └── services/
│       ├── crawl_service.py    # Crawl + index + PageRank trigger
│       └── ranking_service.py  # PageRank recomputation & config service
├── frontend/
│   ├── index.html              # Search home page
│   ├── results.html            # Ranked results with full score breakdown
│   ├── admin.html              # Crawler, weights, and PageRank console
│   ├── css/style.css
│   └── js/{search,results,admin}.js
├── data/
│   ├── search_engine.db        # Pre-seeded SQLite database
│   └── sample_pages.json       # Interconnected 12-page sample dataset
└── tests/
    ├── test_weighted_zone.py
    ├── test_tfidf.py
    └── test_pagerank.py
```

---

## Running the Application

1. Install dependencies (if not already installed):
   ```bash
   pip install -r requirements.txt
   ```
2. Start the FastAPI server from the `Web-Page-Ranking/` directory:
   ```bash
   uvicorn backend.main:app --reload
   ```
3. Open your browser at:
   - Search UI: `http://127.0.0.1:8000/`
   - Admin & Crawler Console: `http://127.0.0.1:8000/admin.html`

## Running Unit Tests

```bash
pytest -v
```

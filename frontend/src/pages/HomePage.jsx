import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

const SAMPLE_QUERIES = [
  "pagerank teleportation",
  "tf-idf inverse document frequency",
  "soundex",
  "skip pointers",
  "web crawler",
];

export default function HomePage() {
  const [query, setQuery] = useState("");
  const [statusText, setStatusText] = useState("Loading index status...");
  const navigate = useNavigate();

  useEffect(() => {
    document.title = "Web Page Ranking Search Engine";
    fetch("/api/stats")
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        setStatusText(
          `${data.total_pages} textbook & web pages and ${data.total_links} directed hyperlink edges currently indexed in SQLite.`
        );
      })
      .catch(() => {
        setStatusText("Index status unavailable until backend is running.");
      });
  }, []);

  function submitSearch(q) {
    const trimmed = q.trim();
    if (!trimmed) return;
    navigate(`/results?q=${encodeURIComponent(trimmed)}`);
  }

  return (
    <main className="container">
      <section className="hero">
        <h1>Mini-Google Web Page Ranking Search</h1>
        <p>
          Finds pages matching your search words using <strong>TF-IDF</strong> and ranks them from
          most trustworthy to least trustworthy using the <strong>PageRank</strong> link-analysis algorithm.
        </p>

        <form
          className="search-form"
          onSubmit={(e) => {
            e.preventDefault();
            submitSearch(query);
          }}
        >
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search textbook & indexed pages (e.g. pagerank teleportation, tf-idf, soundex)..."
            autoComplete="off"
            required
          />
          <button type="submit" className="btn btn-primary">
            Search
          </button>
        </form>

        <div className="sample-queries">
          {SAMPLE_QUERIES.map((q) => (
            <button
              key={q}
              type="button"
              className="chip"
              onClick={() => submitSearch(q)}
            >
              {q}
            </button>
          ))}
        </div>
      </section>

      <section className="grid-2">
        <article className="card">
          <span className="algo-ref">Algorithm 1 · Ch. 6, Sec. 6.2.1–6.2.2</span>
          <h3>1. TF-IDF Keyword Matching</h3>
          <p className="result-snippet">
            Matches your search terms across indexed pages and scores relevance using term frequency
            and <code>log10(N / df)</code> inverse document frequency, normalized to <code>[0, 1]</code>.
          </p>
        </article>
        <article className="card">
          <span className="algo-ref">Algorithm 2 · Ch. 21, Sec. 21.2</span>
          <h3>2. PageRank Link Trustworthiness</h3>
          <p className="result-snippet">
            Models incoming citations across the directed web graph as a Markov chain with teleportation
            probability <strong>&alpha; = 0.1</strong> to rank trustworthy authorities above weak or spam pages.
          </p>
        </article>
      </section>

      <p style={{ textAlign: "center", color: "var(--text-muted)", marginTop: "1.5rem", fontSize: "0.9rem" }}>
        {statusText}
      </p>
    </main>
  );
}

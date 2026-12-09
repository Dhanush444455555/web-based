import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { formatScore, getPageReaderPath, isSyntheticTextbookUrl } from "../utils/url";

function ZoneBadge({ label, terms }) {
  const hit = terms && terms.length > 0;
  return (
    <span className={`zone-badge ${hit ? "hit" : ""}`}>
      {label}: {hit ? terms.join(", ") : "none"}
    </span>
  );
}

export default function ResultsPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const activeQuery = (searchParams.get("q") || "").trim();

  const [inputValue, setInputValue] = useState(activeQuery);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setInputValue(activeQuery);
    if (!activeQuery) {
      document.title = "Search Results - Web Page Ranking";
      setData(null);
      setError("");
      return;
    }

    document.title = `${activeQuery} - Search Results`;
    setLoading(true);
    setError("");
    fetch(`/api/search?q=${encodeURIComponent(activeQuery)}`)
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok) throw new Error(json.detail || `HTTP ${res.status}`);
        return json;
      })
      .then((json) => {
        setData(json);
      })
      .catch((err) => {
        setError(err.message || "Search failed.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, [activeQuery]);

  function handleSubmit(e) {
    e.preventDefault();
    const next = inputValue.trim();
    if (!next) return;
    navigate(`/results?q=${encodeURIComponent(next)}`);
  }

  return (
    <main className="container">
      <div className="results-header">
        <form className="search-form" style={{ margin: 0, maxWidth: "none" }} onSubmit={handleSubmit}>
          <input
            type="search"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Search indexed pages..."
            required
          />
          <button type="submit" className="btn btn-primary">
            Search
          </button>
        </form>
        <p className="results-meta" style={{ marginTop: "0.75rem" }}>
          {!activeQuery
            ? "Enter a query above to search indexed pages."
            : loading
            ? `Searching for "${activeQuery}"...`
            : error
            ? "Failed to execute search."
            : data
            ? `${data.total_results} matching page(s) out of ${data.total_indexed_pages} indexed for "${data.query}"`
            : ""}
        </p>

        {data?.config && (
          <div className="formula-banner">
            <strong>Active 2-Algorithm Formula:</strong> Final Score ={" "}
            {data.config.text_relevance_weight} &times; Normalized TF-IDF +{" "}
            {data.config.pagerank_weight} &times; Normalized PageRank (&alpha; ={" "}
            {data.config.teleportation_prob})
          </div>
        )}
      </div>

      {error && (
        <div className="card status-box err" style={{ display: "block" }}>
          Error: {error}
        </div>
      )}

      {!loading && !error && data && data.results.length === 0 && (
        <div className="card empty-state">
          <h3>No matching webpages found</h3>
          <p>
            Try another query or crawl additional pages in the{" "}
            <Link to="/admin">Admin Console</Link>.
          </p>
        </div>
      )}

      {!loading && !error && data && data.results.length > 0 && (
        <section>
          {data.results.map((item, idx) => {
            const z = item.matched_zones || {};
            const synthetic = isSyntheticTextbookUrl(item.url);
            const readerPath = getPageReaderPath(item.url);
            return (
              <article key={item.url} className="result-card">
                <div className="result-top">
                  <div>
                    <h2 className="result-title">
                      <span className="result-rank">#{idx + 1}</span>{" "}
                      {synthetic ? (
                        <Link to={readerPath}>{item.title}</Link>
                      ) : (
                        <a href={item.url} target="_blank" rel="noopener noreferrer">
                          {item.title}
                        </a>
                      )}
                    </h2>
                    <div className="result-url">
                      {item.url} &middot;{" "}
                      <Link to={readerPath}>
                        {synthetic ? "Read Textbook Content" : "View Indexed Content"}
                      </Link>
                    </div>
                  </div>
                  <div className="final-pill">
                    <small>Final Score</small>
                    <strong>{formatScore(item.final_score)}</strong>
                  </div>
                </div>

                <p className="result-snippet">{item.snippet || item.headings}</p>

                <div className="score-grid">
                  <div className="score-item">
                    <span>TF-IDF (Raw / Norm)</span>
                    <strong>
                      {formatScore(item.tfidf_score)} / {formatScore(item.normalized_tfidf_score)}
                    </strong>
                  </div>
                  <div className="score-item">
                    <span>PageRank Trust (Raw / Norm)</span>
                    <strong>
                      {Number(item.pagerank_score).toFixed(5)} /{" "}
                      {formatScore(item.normalized_pagerank_score)}
                    </strong>
                  </div>
                  <div className="score-item">
                    <span>Matched Terms</span>
                    <strong>{(item.matched_terms || []).join(", ") || "none"}</strong>
                  </div>
                </div>

                <div className="zone-badges">
                  <ZoneBadge label="Title" terms={z.title} />
                  <ZoneBadge label="Headings" terms={z.headings} />
                  <ZoneBadge label="Body" terms={z.body} />
                </div>
              </article>
            );
          })}
        </section>
      )}
    </main>
  );
}

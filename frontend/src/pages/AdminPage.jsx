import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getPageReaderPath, isSyntheticTextbookUrl } from "../utils/url";

function PageAnchor({ url, label }) {
  if (isSyntheticTextbookUrl(url)) {
    return <Link to={getPageReaderPath(url)}>{label || url}</Link>;
  }
  return (
    <a href={url} target="_blank" rel="noopener noreferrer">
      {label || url}
    </a>
  );
}

export default function AdminPage() {
  const [stats, setStats] = useState(null);
  const [activeDetail, setActiveDetail] = useState(null);
  const [filterText, setFilterText] = useState("");

  const [seedUrls, setSeedUrls] = useState("");
  const [maxPages, setMaxPages] = useState(10);
  const [maxDepth, setMaxDepth] = useState(1);
  const [sameDomain, setSameDomain] = useState(true);
  const [crawlStatus, setCrawlStatus] = useState({ msg: "", err: false });

  const [tfidfWeight, setTfidfWeight] = useState(0.6);
  const [pagerankWeight, setPagerankWeight] = useState(0.4);
  const [alpha, setAlpha] = useState(0.1);
  const [configStatus, setConfigStatus] = useState({ msg: "", err: false });

  async function loadStats() {
    const res = await fetch("/api/stats");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    setStats(data);
    setTfidfWeight(data.config.text_relevance_weight);
    setPagerankWeight(data.config.pagerank_weight);
    setAlpha(data.config.teleportation_prob);
  }

  useEffect(() => {
    document.title = "Crawler & Ranking Admin - Web Page Ranking";
    loadStats().catch((err) =>
      setCrawlStatus({ msg: `Failed to load stats: ${err.message}`, err: true })
    );
  }, []);

  async function handleCrawlSubmit(e) {
    e.preventDefault();
    const urls = seedUrls
      .split(/\r?\n/)
      .map((u) => u.trim())
      .filter(Boolean);
    if (!urls.length) {
      setCrawlStatus({ msg: "Please enter at least one seed URL.", err: true });
      return;
    }

    setCrawlStatus({ msg: "Crawling pages and updating PageRank...", err: false });
    try {
      const res = await fetch("/api/crawl", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          urls,
          max_pages: Number(maxPages),
          max_depth: Number(maxDepth),
          same_domain_only: sameDomain,
        }),
      });
      const result = await res.json();
      if (!res.ok) throw new Error(result.detail || `HTTP ${res.status}`);
      const failedCount = Object.keys(result.failed_urls || {}).length;
      setCrawlStatus({
        msg: `${result.message} Failed URLs: ${failedCount}. Total pages: ${result.total_pages_in_db}.`,
        err: result.crawled_count === 0 && failedCount > 0,
      });
      await loadStats();
    } catch (err) {
      setCrawlStatus({ msg: `Crawl failed: ${err.message}`, err: true });
    }
  }

  async function handleRecompute() {
    setCrawlStatus({ msg: "Recomputing PageRank...", err: false });
    try {
      const res = await fetch("/api/recompute-pagerank", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setCrawlStatus({
        msg: `PageRank recomputed over ${data.total_pages} pages (${data.total_edges} edges, ${data.dangling_nodes} dangling nodes) in ${data.iterations} iterations.`,
        err: false,
      });
      await loadStats();
    } catch (err) {
      setCrawlStatus({ msg: `Recompute failed: ${err.message}`, err: true });
    }
  }

  async function handleLoadSample() {
    setCrawlStatus({ msg: "Reloading textbook dataset...", err: false });
    try {
      const res = await fetch("/api/load-sample", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setCrawlStatus({ msg: data.message, err: false });
      await loadStats();
    } catch (err) {
      setCrawlStatus({ msg: `Failed to load textbook dataset: ${err.message}`, err: true });
    }
  }

  async function handleSaveConfig(e) {
    e.preventDefault();
    try {
      const res = await fetch("/api/config", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text_relevance_weight: Number(tfidfWeight),
          pagerank_weight: Number(pagerankWeight),
          teleportation_prob: Number(alpha),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      setConfigStatus({ msg: "Configuration saved.", err: false });
      await loadStats();
    } catch (err) {
      setConfigStatus({ msg: `Failed to save configuration: ${err.message}`, err: true });
    }
  }

  async function handleDelete(url) {
    const res = await fetch(`/api/pages?url=${encodeURIComponent(url)}`, { method: "DELETE" });
    if (res.ok) {
      setCrawlStatus({ msg: `Deleted ${url} and updated PageRank.`, err: false });
      await loadStats();
    } else {
      setCrawlStatus({ msg: `Failed to delete ${url}.`, err: true });
    }
  }

  const filteredPages = (stats?.pages || []).filter((p) => {
    const q = filterText.trim().toLowerCase();
    if (!q) return true;
    return p.title.toLowerCase().includes(q) || p.url.toLowerCase().includes(q);
  });

  const danglingSet = new Set(stats?.dangling_urls || []);
  const danglingPages = (stats?.pages || []).filter((p) => danglingSet.has(p.url));

  return (
    <main className="container">
      <section className="stat-grid">
        {[
          { key: "pages", label: "Indexed Webpages", val: stats?.total_pages ?? "-" },
          { key: "links", label: "Directed Link Edges", val: stats?.total_links ?? "-" },
          { key: "dangling", label: "Dangling Nodes", val: stats?.dangling_nodes ?? "-" },
          { key: "alpha", label: "Teleportation (\u03B1)", val: stats?.config?.teleportation_prob ?? "-" },
        ].map((card) => (
          <button
            key={card.key}
            type="button"
            className={`stat-card stat-card-btn ${activeDetail === card.key ? "active" : ""}`}
            aria-expanded={activeDetail === card.key}
            onClick={() => setActiveDetail(activeDetail === card.key ? null : card.key)}
          >
            <span>{card.label}</span>
            <strong>{card.val}</strong>
            <small className="stat-hint">Click to inspect</small>
          </button>
        ))}
      </section>

      {activeDetail && stats && (
        <section className="card stat-detail-panel">
          <div className="detail-panel-header">
            <h2 style={{ margin: 0, fontSize: "1.08rem" }}>
              {activeDetail === "pages" && `Indexed Webpages (${stats.total_pages})`}
              {activeDetail === "links" && `Directed Link Edges (${stats.total_links})`}
              {activeDetail === "dangling" && `Dangling Nodes (${stats.dangling_nodes})`}
              {activeDetail === "alpha" &&
                `Teleportation (\u03B1 = ${stats.config.teleportation_prob}) & Two-Algorithm Config`}
            </h2>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ padding: "0.3rem 0.7rem", fontSize: "0.82rem" }}
              onClick={() => setActiveDetail(null)}
            >
              Close
            </button>
          </div>

          <div style={{ marginTop: "0.85rem" }}>
            {activeDetail === "pages" && (
              <div className="detail-list">
                {stats.pages.slice(0, 40).map((p) => (
                  <div key={p.url} className="detail-item">
                    <div>
                      <strong>
                        <PageAnchor url={p.url} label={p.title} />
                      </strong>
                      <div className="detail-sub">
                        <PageAnchor url={p.url} label={p.url} />
                      </div>
                      <div className="detail-meta">
                        Inlinks: <strong>{p.inlink_count}</strong> &middot; Outlinks:{" "}
                        <strong>{p.outlink_count}</strong> &middot; PageRank:{" "}
                        <code>{Number(p.pagerank_score).toFixed(6)}</code>
                      </div>
                    </div>
                    <Link
                      className="btn btn-secondary"
                      style={{ fontSize: "0.8rem", padding: "0.35rem 0.7rem" }}
                      to={getPageReaderPath(p.url)}
                    >
                      {isSyntheticTextbookUrl(p.url) ? "Read Textbook Content" : "View Content"}
                    </Link>
                  </div>
                ))}
                {stats.pages.length > 40 && (
                  <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", margin: 0 }}>
                    Showing first 40 of {stats.pages.length} indexed pages. Use the table below to search all pages.
                  </p>
                )}
              </div>
            )}

            {activeDetail === "links" && (
              <div className="detail-list">
                {stats.edges.slice(0, 60).map((edge, i) => (
                  <div key={`${edge.source_url}->${edge.target_url}`} className="edge-row">
                    <span className="edge-index">#{i + 1}</span>
                    <div className="edge-nodes">
                      <span>
                        <PageAnchor url={edge.source_url} label={edge.source_title} />
                      </span>
                      <span className="edge-arrow">&rarr;</span>
                      <span>
                        <PageAnchor url={edge.target_url} label={edge.target_title} />
                      </span>
                    </div>
                  </div>
                ))}
                {stats.edges.length > 60 && (
                  <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", margin: 0 }}>
                    Showing first 60 of {stats.edges.length} directed edges.
                  </p>
                )}
              </div>
            )}

            {activeDetail === "dangling" && (
              <>
                <p style={{ fontSize: "0.88rem", color: "var(--text-muted)", margin: "0 0 0.75rem" }}>
                  Pages with <strong>0 outgoing links</strong> to indexed pages. During PageRank power iteration,
                  their probability mass is redistributed uniformly across all indexed pages so total probability stays 1.0.
                </p>
                <div className="detail-list">
                  {danglingPages.map((p) => (
                    <div key={p.url} className="detail-item">
                      <div>
                        <strong>
                          <PageAnchor url={p.url} label={p.title} />
                        </strong>
                        <div className="detail-sub">
                          <PageAnchor url={p.url} label={p.url} />
                        </div>
                        <div className="detail-meta">
                          Inlinks: <strong>{p.inlink_count}</strong> &middot; Outlinks: <strong>0</strong> &middot;
                          PageRank: <code>{Number(p.pagerank_score).toFixed(6)}</code>
                        </div>
                      </div>
                      <Link
                        className="btn btn-secondary"
                        style={{ fontSize: "0.8rem", padding: "0.35rem 0.7rem" }}
                        to={getPageReaderPath(p.url)}
                      >
                        Read Textbook Content
                      </Link>
                    </div>
                  ))}
                </div>
              </>
            )}

            {activeDetail === "alpha" && (
              <>
                <p style={{ fontSize: "0.9rem", color: "var(--text-muted)", margin: "0 0 0.85rem" }}>
                  At each step, the random surfer follows an outgoing link with damping probability{" "}
                  <code>1 - &alpha; = {(1 - Number(stats.config.teleportation_prob)).toFixed(2)}</code> or teleports
                  uniformly to any page with probability <code>&alpha; = {stats.config.teleportation_prob}</code>.
                </p>
                <div className="score-grid">
                  <div className="score-item">
                    <span>TF-IDF Weight</span>
                    <strong>{stats.config.text_relevance_weight}</strong>
                  </div>
                  <div className="score-item">
                    <span>PageRank Trust Weight</span>
                    <strong>{stats.config.pagerank_weight}</strong>
                  </div>
                  <div className="score-item">
                    <span>Teleportation (&alpha;) / Damping</span>
                    <strong>
                      {stats.config.teleportation_prob} /{" "}
                      {(1 - Number(stats.config.teleportation_prob)).toFixed(2)}
                    </strong>
                  </div>
                </div>
              </>
            )}
          </div>
        </section>
      )}

      <div className="grid-2">
        <section className="card">
          <h2>Live Web Crawler</h2>
          <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginTop: 0 }}>
            Enter one seed URL per line to crawl real webpages, extract links, and update PageRank.
          </p>
          <form onSubmit={handleCrawlSubmit}>
            <div className="form-group">
              <label htmlFor="seed-urls">Seed URLs (one per line)</label>
              <textarea
                id="seed-urls"
                rows={4}
                value={seedUrls}
                onChange={(e) => setSeedUrls(e.target.value)}
                placeholder="https://example.com"
              />
            </div>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="max-pages">Max Pages</label>
                <input
                  id="max-pages"
                  type="number"
                  min="1"
                  max="100"
                  value={maxPages}
                  onChange={(e) => setMaxPages(e.target.value)}
                />
              </div>
              <div className="form-group">
                <label htmlFor="max-depth">Max Depth</label>
                <input
                  id="max-depth"
                  type="number"
                  min="0"
                  max="5"
                  value={maxDepth}
                  onChange={(e) => setMaxDepth(e.target.value)}
                />
              </div>
            </div>
            <div className="form-group" style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <input
                id="same-domain"
                type="checkbox"
                checked={sameDomain}
                onChange={(e) => setSameDomain(e.target.checked)}
                style={{ width: "auto" }}
              />
              <label htmlFor="same-domain" style={{ margin: 0 }}>
                Restrict BFS crawl to same domain
              </label>
            </div>
            <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
              <button type="submit" className="btn btn-primary">
                Crawl &amp; Index
              </button>
              <button type="button" className="btn btn-secondary" onClick={handleRecompute}>
                Recompute PageRank
              </button>
              <button type="button" className="btn btn-secondary" onClick={handleLoadSample}>
                Reload Textbook Dataset
              </button>
            </div>
          </form>
          {crawlStatus.msg && (
            <div className={`status-box ${crawlStatus.err ? "err" : "ok"}`}>{crawlStatus.msg}</div>
          )}
        </section>

        <section className="card">
          <h2>Two-Algorithm Ranking Configuration</h2>
          <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", marginTop: 0 }}>
            Balance keyword relevance (TF-IDF) against link authority (PageRank).
          </p>
          <form onSubmit={handleSaveConfig}>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="cfg-tfidf">TF-IDF Weight</label>
                <input
                  id="cfg-tfidf"
                  type="number"
                  step="0.05"
                  min="0"
                  value={tfidfWeight}
                  onChange={(e) => setTfidfWeight(e.target.value)}
                />
              </div>
              <div className="form-group">
                <label htmlFor="cfg-pr">PageRank Weight</label>
                <input
                  id="cfg-pr"
                  type="number"
                  step="0.05"
                  min="0"
                  value={pagerankWeight}
                  onChange={(e) => setPagerankWeight(e.target.value)}
                />
              </div>
            </div>
            <div className="form-group">
              <label htmlFor="cfg-alpha">PageRank Teleportation (&alpha;)</label>
              <input
                id="cfg-alpha"
                type="number"
                step="0.05"
                min="0.01"
                max="0.99"
                value={alpha}
                onChange={(e) => setAlpha(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary">
              Save Weights &amp; Update PageRank
            </button>
          </form>
          {configStatus.msg && (
            <div className={`status-box ${configStatus.err ? "err" : "ok"}`}>{configStatus.msg}</div>
          )}
        </section>
      </div>

      <section className="card" style={{ marginTop: "1.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
          <h2 style={{ margin: 0 }}>Indexed Webpages ({filteredPages.length})</h2>
          <input
            type="search"
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Filter pages by title or URL..."
            style={{ maxWidth: "300px", padding: "0.45rem 0.75rem", borderRadius: "8px", border: "1px solid var(--border)" }}
          />
        </div>
        <div className="table-wrap" style={{ marginTop: "0.75rem" }}>
          <table>
            <thead>
              <tr>
                <th>Title &amp; URL</th>
                <th>Inlinks</th>
                <th>Outlinks</th>
                <th>PageRank Score</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredPages.length === 0 ? (
                <tr>
                  <td colSpan="5">No matching pages found.</td>
                </tr>
              ) : (
                filteredPages.map((page) => (
                  <tr key={page.url}>
                    <td>
                      <strong>
                        <PageAnchor url={page.url} label={page.title} />
                      </strong>
                      <br />
                      <span style={{ fontSize: "0.8rem" }}>
                        <PageAnchor url={page.url} label={page.url} />
                      </span>
                      {!isSyntheticTextbookUrl(page.url) && (
                        <span style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                          {" "}
                          &middot; <Link to={getPageReaderPath(page.url)}>View Content</Link>
                        </span>
                      )}
                    </td>
                    <td>{page.inlink_count}</td>
                    <td>{page.outlink_count}</td>
                    <td>
                      <code>{Number(page.pagerank_score).toFixed(6)}</code>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-danger"
                        onClick={() => handleDelete(page.url)}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}

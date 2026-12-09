import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { getPageReaderPath, isSyntheticTextbookUrl } from "../utils/url";

function renderParagraphs(text) {
  return String(text || "")
    .split(/\n{2,}/)
    .map((p) => p.trim())
    .filter(Boolean);
}

function LinkList({ links, emptyMessage }) {
  if (!links || links.length === 0) {
    return (
      <p style={{ color: "var(--text-muted)", fontSize: "0.88rem", margin: 0 }}>
        {emptyMessage}
      </p>
    );
  }
  return (
    <div className="detail-list">
      {links.map((link) =>
        link.indexed ? (
          <Link key={link.url} className="link-pill" to={getPageReaderPath(link.url)}>
            <strong>{link.title || link.url}</strong>
            <small>{link.url}</small>
          </Link>
        ) : (
          <a
            key={link.url}
            className="link-pill"
            href={link.url}
            target="_blank"
            rel="noopener noreferrer"
          >
            <strong>{link.title || link.url}</strong>
            <small>{link.url}</small>
          </a>
        )
      )}
    </div>
  );
}

export default function PageDetailPage() {
  const [searchParams] = useSearchParams();
  const url = (searchParams.get("url") || "").trim();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(Boolean(url));
  const [error, setError] = useState("");

  useEffect(() => {
    if (!url) {
      setData(null);
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");
    fetch(`/api/page?url=${encodeURIComponent(url)}`)
      .then(async (res) => {
        const json = await res.json();
        if (!res.ok) throw new Error(json.detail || `HTTP ${res.status}`);
        return json;
      })
      .then((json) => {
        setData(json);
        document.title = `${json.title} - Web Page Ranking`;
      })
      .catch((err) => {
        setError(err.message || "Failed to load page.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, [url]);

  return (
    <main className="container">
      <div style={{ marginBottom: "1rem", display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => {
            if (window.history.length > 1) window.history.back();
            else window.location.assign("/admin");
          }}
        >
          &larr; Back
        </button>
        <Link className="btn btn-secondary" to="/admin">
          Crawler &amp; Ranking Admin
        </Link>
      </div>

      {!url && (
        <div className="card status-box err" style={{ display: "block" }}>
          Missing <code>url</code> query parameter.
        </div>
      )}

      {loading && <div className="card">Loading textbook &amp; webpage content...</div>}

      {error && (
        <div className="card status-box err" style={{ display: "block" }}>
          Failed to load page: {error}
        </div>
      )}

      {!loading && !error && data && (
        <>
          <article className="card">
            <div className="result-top">
              <div>
                <span className="algo-ref">
                  {data.textbook_chapter || "Indexed Webpage"}
                </span>
                <h1 style={{ margin: "0.25rem 0 0.35rem", fontSize: "1.55rem" }}>
                  {data.title}
                </h1>
                <div className="result-url">{data.url}</div>
              </div>
              <div className="final-pill">
                <small>PageRank Score</small>
                <strong>{Number(data.pagerank_score).toFixed(6)}</strong>
              </div>
            </div>

            {!isSyntheticTextbookUrl(data.url) && (
              <div style={{ marginTop: "0.9rem" }}>
                <a
                  className="btn btn-secondary"
                  href={data.url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Open Original URL &nearr;
                </a>
              </div>
            )}
          </article>

          {(data.textbook_sections || []).length > 0 && (
            <section className="card" style={{ marginTop: "1.25rem" }}>
              <h2>Textbook Content (Manning, Raghavan &amp; Sch&uuml;tze)</h2>
              {data.textbook_sections.map((sec, idx) => (
                <div key={idx} className="textbook-section">
                  <h3>{sec.heading}</h3>
                  {renderParagraphs(sec.content).map((para, pIdx) => (
                    <p key={pIdx}>{para}</p>
                  ))}
                  {sec.formula && <pre className="formula-block">{sec.formula}</pre>}
                </div>
              ))}
            </section>
          )}

          <section className="card" style={{ marginTop: "1.25rem" }}>
            <h2>Indexed Document Fields</h2>
            <div className="zone-detail-box">
              <strong>Title</strong>
              <p>{data.title}</p>
            </div>
            <div className="zone-detail-box">
              <strong>Headings</strong>
              <p>{data.headings || "No headings extracted."}</p>
            </div>
            <div className="zone-detail-box">
              <strong>Extracted Body Text</strong>
              {data.body ? (
                renderParagraphs(data.body).map((para, i) => <p key={i}>{para}</p>)
              ) : (
                <p>No body text extracted.</p>
              )}
            </div>
            <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginTop: "0.65rem" }}>
              Indexed at: <code>{data.crawled_at}</code>
            </div>
          </section>

          <div className="grid-2" style={{ marginTop: "1.25rem" }}>
            <section className="card">
              <h3>Outgoing Links ({data.outlinks.length})</h3>
              <LinkList links={data.outlinks} emptyMessage="Dangling node: no outgoing links." />
            </section>
            <section className="card">
              <h3>Incoming Links / Cited By ({data.inlinks.length})</h3>
              <LinkList links={data.inlinks} emptyMessage="No indexed pages link to this page." />
            </section>
          </div>
        </>
      )}
    </main>
  );
}

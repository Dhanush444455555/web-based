function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmt(num) {
  return Number(num ?? 0).toFixed(4);
}

function isSyntheticTextbookUrl(url) {
  return String(url || "").startsWith("https://ir-textbook.example.edu/");
}

function getPageReaderUrl(url) {
  return `/page.html?url=${encodeURIComponent(url)}`;
}

function buildZoneBadge(label, terms) {
  const hit = terms && terms.length > 0;
  const suffix = hit ? `: ${terms.map(escapeHtml).join(", ")}` : ": none";
  return `<span class="zone-badge ${hit ? "hit" : ""}">${label}${suffix}</span>`;
}

async function runSearch(query) {
  const summaryEl = document.getElementById("results-summary");
  const bannerEl = document.getElementById("formula-banner");
  const listEl = document.getElementById("results-list");

  summaryEl.textContent = `Searching for "${query}"...`;
  listEl.innerHTML = "";

  try {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();

    summaryEl.textContent = `${data.total_results} matching page(s) out of ${data.total_indexed_pages} indexed for "${data.query}"`;

    const cfg = data.config;
    bannerEl.innerHTML =
      `<strong>Active Ranking Formula:</strong> ` +
      `Text Relevance = ${cfg.zone_weight} &times; Zone Score (Title ${cfg.title_weight}, Headings ${cfg.headings_weight}, Body ${cfg.body_weight}) ` +
      `+ ${cfg.tfidf_weight} &times; Normalized TF-IDF &nbsp;|&nbsp; ` +
      `Final Score = ${cfg.text_relevance_weight} &times; Text Relevance + ${cfg.pagerank_weight} &times; Normalized PageRank (&alpha; = ${cfg.teleportation_prob})`;

    if (data.results.length === 0) {
      listEl.innerHTML = `
        <div class="card empty-state">
          <h3>No matching webpages found</h3>
          <p>Try another query or crawl additional pages in the <a href="/admin.html">Admin Console</a>.</p>
        </div>
      `;
      return;
    }

    listEl.innerHTML = data.results
      .map((item, idx) => {
        const z = item.matched_zones || {};
        return `
          <article class="result-card">
            <div class="result-top">
              <div>
                <h2 class="result-title">
                  <span class="result-rank">#${idx + 1}</span>
                  <a href="${isSyntheticTextbookUrl(item.url) ? getPageReaderUrl(item.url) : escapeHtml(item.url)}"${isSyntheticTextbookUrl(item.url) ? "" : ' target="_blank" rel="noopener noreferrer"'}>${escapeHtml(item.title)}</a>
                </h2>
                <div class="result-url">
                  ${escapeHtml(item.url)}
                  &nbsp;&middot;&nbsp;
                  <a href="${getPageReaderUrl(item.url)}">${isSyntheticTextbookUrl(item.url) ? "Read Textbook Content" : "View Indexed Content"}</a>
                </div>
              </div>
              <div class="final-pill">
                <small>Final Score</small>
                <strong>${fmt(item.final_score)}</strong>
              </div>
            </div>

            <p class="result-snippet">${escapeHtml(item.snippet || item.headings)}</p>

            <div class="score-grid">
              <div class="score-item">
                <span>Weighted Zone Score</span>
                <strong>${fmt(item.zone_score)}</strong>
              </div>
              <div class="score-item">
                <span>TF-IDF (Raw / Norm)</span>
                <strong>${fmt(item.tfidf_score)} / ${fmt(item.normalized_tfidf_score)}</strong>
              </div>
              <div class="score-item">
                <span>Text Relevance</span>
                <strong>${fmt(item.text_relevance_score)}</strong>
              </div>
              <div class="score-item">
                <span>PageRank (Raw / Norm)</span>
                <strong>${Number(item.pagerank_score).toFixed(5)} / ${fmt(item.normalized_pagerank_score)}</strong>
              </div>
            </div>

            <div class="zone-badges">
              ${buildZoneBadge("Title", z.title)}
              ${buildZoneBadge("Headings", z.headings)}
              ${buildZoneBadge("Body", z.body)}
            </div>
          </article>
        `;
      })
      .join("");
  } catch (err) {
    summaryEl.textContent = "Failed to execute search.";
    listEl.innerHTML = `<div class="card status-box err" style="display:block;">Error: ${escapeHtml(err.message)}</div>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);
  const query = (params.get("q") || "").trim();
  const form = document.getElementById("results-search-form");
  const input = document.getElementById("results-search-input");

  input.value = query;
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const nextQuery = input.value.trim();
    if (!nextQuery) return;
    window.location.href = `/results.html?q=${encodeURIComponent(nextQuery)}`;
  });

  if (query) {
    runSearch(query);
  } else {
    document.getElementById("results-summary").textContent = "Enter a query above to search indexed pages.";
  }
});

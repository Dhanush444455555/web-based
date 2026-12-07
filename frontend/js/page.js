function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function isSyntheticTextbookUrl(url) {
  return String(url || "").startsWith("https://ir-textbook.example.edu/");
}

function renderLinkList(links, emptyMessage) {
  if (!links || !links.length) {
    return `<p style="color: var(--text-muted); font-size: 0.88rem; margin: 0;">${escapeHtml(emptyMessage)}</p>`;
  }

  return `<div class="detail-list">
    ${links
      .map((link) => {
        const href = link.indexed
          ? `/page.html?url=${encodeURIComponent(link.url)}`
          : escapeHtml(link.url);
        const externalAttrs = link.indexed ? "" : ' target="_blank" rel="noopener noreferrer"';
        return `
          <a class="link-pill" href="${href}"${externalAttrs}>
            <strong>${escapeHtml(link.title || link.url)}</strong>
            <small>${escapeHtml(link.url)}</small>
          </a>
        `;
      })
      .join("")}
  </div>`;
}

async function loadPageDetail() {
  const container = document.getElementById("page-content");
  const params = new URLSearchParams(window.location.search);
  const url = (params.get("url") || "").trim();

  if (!url) {
    container.innerHTML = '<div class="card status-box err" style="display:block;">Missing <code>url</code> query parameter.</div>';
    return;
  }

  try {
    const response = await fetch(`/api/page?url=${encodeURIComponent(url)}`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || `HTTP ${response.status}`);
    }

    document.title = `${data.title} - Web Page Ranking`;

    const chapterBadge = data.textbook_chapter
      ? `<span class="algo-ref">${escapeHtml(data.textbook_chapter)}</span>`
      : `<span class="algo-ref">Indexed Webpage</span>`;

    const externalButtons = [];
    if (data.textbook_reference_url) {
      externalButtons.push(
        `<a class="btn btn-primary" href="${escapeHtml(data.textbook_reference_url)}" target="_blank" rel="noopener noreferrer">Open Official Stanford IIR Book &nearr;</a>`
      );
    }
    if (!isSyntheticTextbookUrl(data.url)) {
      externalButtons.push(
        `<a class="btn btn-secondary" href="${escapeHtml(data.url)}" target="_blank" rel="noopener noreferrer">Open Original URL &nearr;</a>`
      );
    }

    const textbookHtml = (data.textbook_sections || []).length
      ? `
        <section class="card" style="margin-top: 1.25rem;">
          <h2>Textbook Content (Manning, Raghavan &amp; Sch&uuml;tze)</h2>
          ${data.textbook_sections
            .map(
              (sec) => `
              <div class="textbook-section">
                <h3>${escapeHtml(sec.heading)}</h3>
                <p>${escapeHtml(sec.content)}</p>
                ${sec.formula ? `<pre class="formula-block">${escapeHtml(sec.formula)}</pre>` : ""}
              </div>
            `
            )
            .join("")}
        </section>
      `
      : "";

    container.innerHTML = `
      <article class="card">
        <div class="result-top">
          <div>
            ${chapterBadge}
            <h1 style="margin: 0.25rem 0 0.35rem; font-size: 1.55rem;">${escapeHtml(data.title)}</h1>
            <div class="result-url">${escapeHtml(data.url)}</div>
          </div>
          <div class="final-pill">
            <small>PageRank Score</small>
            <strong>${Number(data.pagerank_score).toFixed(6)}</strong>
          </div>
        </div>

        ${externalButtons.length ? `<div style="display:flex; flex-wrap:wrap; gap:0.6rem; margin-top: 0.9rem;">${externalButtons.join("")}</div>` : ""}
      </article>

      ${textbookHtml}

      <section class="card" style="margin-top: 1.25rem;">
        <h2>Indexed Document Zones</h2>
        <div class="zone-detail-box">
          <strong>Title Zone</strong>
          <p>${escapeHtml(data.title)}</p>
        </div>
        <div class="zone-detail-box">
          <strong>Headings Zone</strong>
          <p>${escapeHtml(data.headings || "No headings extracted.")}</p>
        </div>
        <div class="zone-detail-box">
          <strong>Body Zone</strong>
          <p>${escapeHtml(data.body || "No body text extracted.")}</p>
        </div>
        <div style="font-size: 0.82rem; color: var(--text-muted); margin-top: 0.65rem;">
          Indexed at: <code>${escapeHtml(data.crawled_at)}</code>
        </div>
      </section>

      <div class="grid-2" style="margin-top: 1.25rem;">
        <section class="card">
          <h3>Outgoing Links (${data.outlinks.length})</h3>
          ${renderLinkList(data.outlinks, "Dangling node: no outgoing links.")}
        </section>
        <section class="card">
          <h3>Incoming Links / Cited By (${data.inlinks.length})</h3>
          ${renderLinkList(data.inlinks, "No indexed pages link to this page.")}
        </section>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card status-box err" style="display:block;">Failed to load page: ${escapeHtml(err.message)}</div>`;
  }
}

document.addEventListener("DOMContentLoaded", loadPageDetail);

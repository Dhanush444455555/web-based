function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

let latestStats = null;
let activeStatDetail = null;

function isSyntheticTextbookUrl(url) {
  return String(url || "").startsWith("https://ir-textbook.example.edu/");
}

function getPageReaderUrl(url) {
  return `/page.html?url=${encodeURIComponent(url)}`;
}

function buildPageAnchor(url, label) {
  const safeLabel = escapeHtml(label || url);
  if (isSyntheticTextbookUrl(url)) {
    return `<a href="${getPageReaderUrl(url)}">${safeLabel}</a>`;
  }
  return `<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${safeLabel}</a>`;
}

function renderStatDetailPanel() {
  const panel = document.getElementById("stat-detail-panel");
  const buttons = document.querySelectorAll(".stat-card-btn");

  buttons.forEach((btn) => {
    const isActive = btn.getAttribute("data-detail") === activeStatDetail;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-expanded", String(isActive));
  });

  if (!activeStatDetail || !latestStats) {
    panel.hidden = true;
    panel.innerHTML = "";
    return;
  }

  let title = "";
  let bodyHtml = "";

  if (activeStatDetail === "pages") {
    title = `Indexed Webpages (${latestStats.total_pages})`;
    if (!latestStats.pages.length) {
      bodyHtml = '<p style="color: var(--text-muted); margin: 0;">No pages indexed yet.</p>';
    } else {
      bodyHtml = `
        <div class="detail-list">
          ${latestStats.pages
            .map(
              (p) => `
              <div class="detail-item">
                <div>
                  <strong>${buildPageAnchor(p.url, p.title)}</strong>
                  <div class="detail-sub">${buildPageAnchor(p.url, p.url)}</div>
                  <div class="detail-meta">
                    Inlinks: <strong>${p.inlink_count}</strong> &middot;
                    Outlinks: <strong>${p.outlink_count}</strong> &middot;
                    PageRank: <code>${Number(p.pagerank_score).toFixed(6)}</code>
                  </div>
                </div>
                <a class="btn btn-secondary" style="font-size:0.8rem; padding:0.35rem 0.7rem;" href="${getPageReaderUrl(p.url)}">
                  ${isSyntheticTextbookUrl(p.url) ? "Read Textbook Content" : "View Indexed Content"}
                </a>
              </div>
            `
            )
            .join("")}
        </div>
      `;
    }
  } else if (activeStatDetail === "links") {
    const edges = latestStats.edges || [];
    title = `Directed Link Edges (${latestStats.total_links})`;
    if (!edges.length) {
      bodyHtml = '<p style="color: var(--text-muted); margin: 0;">No directed hyperlink edges between indexed pages.</p>';
    } else {
      bodyHtml = `
        <div class="detail-list">
          ${edges
            .map(
              (edge, i) => `
              <div class="edge-row">
                <span class="edge-index">#${i + 1}</span>
                <div class="edge-nodes">
                  <span>${buildPageAnchor(edge.source_url, edge.source_title)}</span>
                  <span class="edge-arrow">&rarr;</span>
                  <span>${buildPageAnchor(edge.target_url, edge.target_title)}</span>
                </div>
              </div>
            `
            )
            .join("")}
        </div>
      `;
    }
  } else if (activeStatDetail === "dangling") {
    const danglingSet = new Set(latestStats.dangling_urls || []);
    const danglingPages = (latestStats.pages || []).filter((p) => danglingSet.has(p.url));
    title = `Dangling Nodes (${latestStats.dangling_nodes})`;
    const explanation =
      '<p style="font-size:0.88rem; color:var(--text-muted); margin:0 0 0.75rem;">Pages with <strong>0 outgoing links</strong> to indexed pages. During PageRank power iteration, their probability mass is redistributed uniformly across all indexed pages so total probability stays 1.0.</p>';
    if (!danglingPages.length) {
      bodyHtml = `${explanation}<p style="color: var(--text-muted); margin: 0;">No dangling nodes in the current graph.</p>`;
    } else {
      bodyHtml = `${explanation}
        <div class="detail-list">
          ${danglingPages
            .map(
              (p) => `
              <div class="detail-item">
                <div>
                  <strong>${buildPageAnchor(p.url, p.title)}</strong>
                  <div class="detail-sub">${buildPageAnchor(p.url, p.url)}</div>
                  <div class="detail-meta">
                    Inlinks: <strong>${p.inlink_count}</strong> &middot;
                    Outlinks: <strong>0</strong> &middot;
                    PageRank: <code>${Number(p.pagerank_score).toFixed(6)}</code>
                  </div>
                </div>
                <a class="btn btn-secondary" style="font-size:0.8rem; padding:0.35rem 0.7rem;" href="${getPageReaderUrl(p.url)}">
                  ${isSyntheticTextbookUrl(p.url) ? "Read Textbook Content" : "View Indexed Content"}
                </a>
              </div>
            `
            )
            .join("")}
        </div>
      `;
    }
  } else if (activeStatDetail === "alpha") {
    const cfg = latestStats.config;
    const followProb = (1 - Number(cfg.teleportation_prob)).toFixed(2);
    title = `Teleportation (\u03B1 = ${cfg.teleportation_prob}) & Active Ranking Config`;
    bodyHtml = `
      <p style="font-size:0.9rem; color:var(--text-muted); margin:0 0 0.85rem;">
        In the PageRank random surfer model (Manning, Raghavan &amp; Sch&uuml;tze, Ch. 21.2), at each step the surfer follows an outgoing link with damping probability <code>1 - \u03B1 = ${followProb}</code> or teleports uniformly to any page with probability <code>\u03B1 = ${cfg.teleportation_prob}</code>.
      </p>
      <div class="score-grid">
        <div class="score-item">
          <span>Zone Weights (Title / Headings / Body)</span>
          <strong>${cfg.title_weight} / ${cfg.headings_weight} / ${cfg.body_weight}</strong>
        </div>
        <div class="score-item">
          <span>Text Relevance (Zone / TF-IDF)</span>
          <strong>${cfg.zone_weight} / ${cfg.tfidf_weight}</strong>
        </div>
        <div class="score-item">
          <span>Final Score (Text Rel. / PageRank)</span>
          <strong>${cfg.text_relevance_weight} / ${cfg.pagerank_weight}</strong>
        </div>
        <div class="score-item">
          <span>Teleportation (\u03B1) / Damping (1 - \u03B1)</span>
          <strong>${cfg.teleportation_prob} / ${followProb}</strong>
        </div>
      </div>
    `;
  }

  panel.innerHTML = `
    <div class="detail-panel-header">
      <h2 style="margin: 0; font-size: 1.08rem;">${escapeHtml(title)}</h2>
      <button type="button" id="close-stat-detail" class="btn btn-secondary" style="padding: 0.3rem 0.7rem; font-size: 0.82rem;">Close</button>
    </div>
    <div style="margin-top: 0.85rem;">${bodyHtml}</div>
  `;
  panel.hidden = false;

  document.getElementById("close-stat-detail").addEventListener("click", () => {
    activeStatDetail = null;
    renderStatDetailPanel();
  });
}

function showStatus(elementId, message, isError = false) {
  const box = document.getElementById(elementId);
  box.textContent = message;
  box.className = `status-box ${isError ? "err" : "ok"}`;
}

async function loadStats() {
  const response = await fetch("/api/stats");
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }
  const data = await response.json();
  latestStats = data;

  document.getElementById("stat-pages").textContent = data.total_pages;
  document.getElementById("stat-links").textContent = data.total_links;
  document.getElementById("stat-dangling").textContent = data.dangling_nodes;
  document.getElementById("stat-alpha").textContent = data.config.teleportation_prob;
  renderStatDetailPanel();

  const cfg = data.config;
  document.getElementById("cfg-title").value = cfg.title_weight;
  document.getElementById("cfg-headings").value = cfg.headings_weight;
  document.getElementById("cfg-body").value = cfg.body_weight;
  document.getElementById("cfg-zone").value = cfg.zone_weight;
  document.getElementById("cfg-tfidf").value = cfg.tfidf_weight;
  document.getElementById("cfg-text").value = cfg.text_relevance_weight;
  document.getElementById("cfg-pr").value = cfg.pagerank_weight;
  document.getElementById("cfg-alpha").value = cfg.teleportation_prob;

  const tbody = document.getElementById("pages-tbody");
  if (!data.pages.length) {
    tbody.innerHTML = '<tr><td colspan="5">No pages indexed yet.</td></tr>';
    return;
  }

  tbody.innerHTML = data.pages
    .map(
      (page) => `
      <tr>
        <td>
          <strong>${buildPageAnchor(page.url, page.title)}</strong><br />
          <span style="font-size:0.8rem;">${buildPageAnchor(page.url, page.url)}</span>
          ${isSyntheticTextbookUrl(page.url) ? "" : `<span style="font-size:0.78rem; color:var(--text-muted);"> &middot; <a href="${getPageReaderUrl(page.url)}">View Indexed Content</a></span>`}
        </td>
        <td>${page.inlink_count}</td>
        <td>${page.outlink_count}</td>
        <td><code>${Number(page.pagerank_score).toFixed(6)}</code></td>
        <td>
          <button type="button" class="btn btn-danger delete-page-btn" data-url="${escapeHtml(page.url)}">Delete</button>
        </td>
      </tr>
    `
    )
    .join("");

  tbody.querySelectorAll(".delete-page-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const url = btn.getAttribute("data-url");
      const res = await fetch(`/api/pages?url=${encodeURIComponent(url)}`, { method: "DELETE" });
      if (res.ok) {
        showStatus("crawl-status", `Deleted ${url} and updated PageRank.`);
        await loadStats();
      } else {
        showStatus("crawl-status", `Failed to delete ${url}.`, true);
      }
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".stat-card-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const detail = btn.getAttribute("data-detail");
      activeStatDetail = activeStatDetail === detail ? null : detail;
      renderStatDetailPanel();
    });
  });

  loadStats().catch((err) => showStatus("crawl-status", `Failed to load stats: ${err.message}`, true));

  document.getElementById("crawl-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const urls = document
      .getElementById("seed-urls")
      .value.split(/\r?\n/)
      .map((u) => u.trim())
      .filter(Boolean);

    if (!urls.length) {
      showStatus("crawl-status", "Please enter at least one seed URL.", true);
      return;
    }

    showStatus("crawl-status", "Crawling pages and updating PageRank...");
    try {
      const response = await fetch("/api/crawl", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          urls,
          max_pages: Number(document.getElementById("max-pages").value),
          max_depth: Number(document.getElementById("max-depth").value),
          same_domain_only: document.getElementById("same-domain").checked,
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.detail || `HTTP ${response.status}`);
      }
      const failedCount = Object.keys(result.failed_urls || {}).length;
      showStatus(
        "crawl-status",
        `${result.message} Failed URLs: ${failedCount}. Total pages: ${result.total_pages_in_db}.`,
        result.crawled_count === 0 && failedCount > 0
      );
      await loadStats();
    } catch (err) {
      showStatus("crawl-status", `Crawl failed: ${err.message}`, true);
    }
  });

  document.getElementById("btn-recompute").addEventListener("click", async () => {
    showStatus("crawl-status", "Recomputing PageRank...");
    try {
      const res = await fetch("/api/recompute-pagerank", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      showStatus(
        "crawl-status",
        `PageRank recomputed over ${data.total_pages} pages (${data.total_edges} edges, ${data.dangling_nodes} dangling nodes) in ${data.iterations} iterations.`
      );
      await loadStats();
    } catch (err) {
      showStatus("crawl-status", `Recompute failed: ${err.message}`, true);
    }
  });

  document.getElementById("btn-load-sample").addEventListener("click", async () => {
    showStatus("crawl-status", "Reloading sample dataset...");
    try {
      const res = await fetch("/api/load-sample", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      showStatus("crawl-status", data.message);
      await loadStats();
    } catch (err) {
      showStatus("crawl-status", `Failed to load sample dataset: ${err.message}`, true);
    }
  });

  document.getElementById("config-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = {
      title_weight: Number(document.getElementById("cfg-title").value),
      headings_weight: Number(document.getElementById("cfg-headings").value),
      body_weight: Number(document.getElementById("cfg-body").value),
      zone_weight: Number(document.getElementById("cfg-zone").value),
      tfidf_weight: Number(document.getElementById("cfg-tfidf").value),
      text_relevance_weight: Number(document.getElementById("cfg-text").value),
      pagerank_weight: Number(document.getElementById("cfg-pr").value),
      teleportation_prob: Number(document.getElementById("cfg-alpha").value),
    };

    try {
      const res = await fetch("/api/config", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      showStatus("config-status", "Configuration saved.");
      await loadStats();
    } catch (err) {
      showStatus("config-status", `Failed to save configuration: ${err.message}`, true);
    }
  });
});

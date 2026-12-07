function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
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

  document.getElementById("stat-pages").textContent = data.total_pages;
  document.getElementById("stat-links").textContent = data.total_links;
  document.getElementById("stat-dangling").textContent = data.dangling_nodes;
  document.getElementById("stat-alpha").textContent = data.config.teleportation_prob;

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
          <strong>${escapeHtml(page.title)}</strong><br />
          <a href="${escapeHtml(page.url)}" target="_blank" rel="noopener noreferrer" style="font-size:0.8rem;">${escapeHtml(page.url)}</a>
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

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("search-form");
  const input = document.getElementById("search-input");
  const statusEl = document.getElementById("index-status");

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const query = input.value.trim();
    if (!query) return;
    window.location.href = `/results.html?q=${encodeURIComponent(query)}`;
  });

  document.querySelectorAll(".chip[data-query]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const q = chip.getAttribute("data-query");
      window.location.href = `/results.html?q=${encodeURIComponent(q)}`;
    });
  });

  fetch("/api/stats")
    .then((res) => res.json())
    .then((data) => {
      statusEl.textContent = `${data.total_pages} webpages and ${data.total_links} hyperlink edges currently indexed in SQLite.`;
    })
    .catch(() => {
      statusEl.textContent = "Index status unavailable until backend is running.";
    });
});

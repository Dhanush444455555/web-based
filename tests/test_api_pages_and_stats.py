"""API tests for stat detail payloads, two-algorithm search (TF-IDF + PageRank), and reader endpoint."""

from fastapi.testclient import TestClient

from backend import database, main
from backend.services.crawl_service import load_sample_and_rank


def test_stats_and_textbook_page_endpoints(tmp_path, monkeypatch):
    db_path = tmp_path / "test_search.db"
    load_sample_and_rank(db_path=db_path, sample_path=database.DEFAULT_SAMPLE_PATH, replace_existing=True)

    monkeypatch.setattr(database, "DEFAULT_DB_PATH", db_path)
    monkeypatch.setattr(main, "DEFAULT_DB_PATH", db_path)

    client = TestClient(main.app)

    stats_res = client.get("/api/stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_pages"] == 121
    assert len(stats["edges"]) == stats["total_links"]
    assert len(stats["dangling_urls"]) == stats["dangling_nodes"]
    assert stats["dangling_nodes"] >= 1
    assert set(stats["config"].keys()) == {
        "text_relevance_weight",
        "pagerank_weight",
        "teleportation_prob",
    }

    page_res = client.get(
        "/api/page",
        params={"url": "https://ir-textbook.example.edu/ch21-21-2-pagerank"},
    )
    assert page_res.status_code == 200
    page = page_res.json()
    assert "Chapter 21" in page["textbook_chapter"]
    assert page["textbook_reference_url"] is None
    assert len(page["textbook_sections"]) >= 2
    assert len(page["outlinks"]) >= 1
    assert len(page["inlinks"]) >= 1

    search_res = client.get("/api/search", params={"q": "soundex"})
    assert search_res.status_code == 200
    search_payload = search_res.json()
    assert search_payload["total_results"] >= 1
    top_result = search_payload["results"][0]
    assert top_result["url"] == "https://ir-textbook.example.edu/ch03-3-4-phonetic-correction"
    assert "zone_score" not in top_result
    assert top_result["normalized_tfidf_score"] >= 0.0
    assert top_result["normalized_pagerank_score"] >= 0.0

    missing_res = client.get("/api/page", params={"url": "https://ir-textbook.example.edu/missing"})
    assert missing_res.status_code == 404

    reader_html_res = client.get("/page")
    assert reader_html_res.status_code == 200
    assert "Web Page Ranking Search Engine" in reader_html_res.text

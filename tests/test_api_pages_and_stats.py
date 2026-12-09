"""API tests for stat detail payloads, full textbook search, and the page reader endpoint."""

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
    assert search_payload["results"][0]["url"] == "https://ir-textbook.example.edu/ch03-3-4-phonetic-correction"

    missing_res = client.get("/api/page", params={"url": "https://ir-textbook.example.edu/missing"})
    assert missing_res.status_code == 404

    reader_html_res = client.get("/page.html")
    assert reader_html_res.status_code == 200
    assert "Textbook" in reader_html_res.text

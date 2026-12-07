"""API tests for stat detail payloads and the textbook page reader endpoint."""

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
    assert stats["total_pages"] == 12
    assert len(stats["edges"]) == stats["total_links"]
    assert len(stats["dangling_urls"]) == stats["dangling_nodes"]
    assert "https://ir-textbook.example.edu/markov-chains-archive" in stats["dangling_urls"]

    page_res = client.get(
        "/api/page",
        params={"url": "https://ir-textbook.example.edu/pagerank-algorithm"},
    )
    assert page_res.status_code == 200
    page = page_res.json()
    assert page["textbook_chapter"]
    assert page["textbook_reference_url"] == "https://nlp.stanford.edu/IR-book/"
    assert len(page["textbook_sections"]) >= 2
    assert len(page["outlinks"]) == 3
    assert len(page["inlinks"]) >= 1

    missing_res = client.get("/api/page", params={"url": "https://ir-textbook.example.edu/missing"})
    assert missing_res.status_code == 404

    reader_html_res = client.get("/page.html")
    assert reader_html_res.status_code == 200
    assert "Textbook" in reader_html_res.text

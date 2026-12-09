"""FastAPI entry point serving the Web Page Ranking API and frontend interface."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.database import (
    DEFAULT_DB_PATH,
    DEFAULT_SAMPLE_PATH,
    delete_page,
    get_all_pages,
    get_config,
    get_graph_stats_data,
    get_page_with_links,
    init_db,
)
from backend.models import (
    CrawlRequest,
    CrawlResponse,
    PageDetailResponse,
    RankingConfig,
    RecomputeResponse,
    SearchResponse,
    StatsResponse,
    TextbookSectionSchema,
)
from backend.search.search_engine import SearchEngine
from backend.services.crawl_service import crawl_and_index, load_sample_and_rank
from backend.services.ranking_service import recompute_pagerank, update_ranking_config
from backend.textbook_content import get_textbook_entry_for_page

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure SQLite database is initialized and seeded with sample data if empty."""
    init_db(DEFAULT_DB_PATH)
    if not get_all_pages(DEFAULT_DB_PATH) and DEFAULT_SAMPLE_PATH.exists():
        load_sample_and_rank(DEFAULT_DB_PATH, DEFAULT_SAMPLE_PATH, replace_existing=False)
    yield


app = FastAPI(
    title="Web Page Ranking Search Engine",
    description=(
        "Information Retrieval search engine implementing Weighted Zone Scoring (Ch. 6.1.1), "
        "TF-IDF (Ch. 6.2.1–6.2.2), and PageRank (Ch. 21.2) from Manning, Raghavan & Schütze."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict:
    """Simple health probe."""
    return {"status": "ok"}


@app.get("/api/search", response_model=SearchResponse)
def search_pages(q: str = Query(..., min_length=1, description="Search query string")) -> SearchResponse:
    """Search indexed pages and return combined + individual algorithm scores."""
    engine = SearchEngine.from_database(DEFAULT_DB_PATH)
    return engine.search(q)


@app.post("/api/crawl", response_model=CrawlResponse)
def run_crawl(request: CrawlRequest) -> CrawlResponse:
    """Crawl seed URLs, persist pages & links, and recompute PageRank."""
    return crawl_and_index(request, db_path=DEFAULT_DB_PATH)


@app.post("/api/recompute-pagerank", response_model=RecomputeResponse)
def trigger_pagerank_recompute() -> RecomputeResponse:
    """Recompute PageRank scores over all indexed pages and hyperlinks."""
    return recompute_pagerank(db_path=DEFAULT_DB_PATH)


@app.post("/api/load-sample")
def load_sample() -> dict:
    """Reload the interconnected sample webpage dataset and recompute PageRank."""
    if not DEFAULT_SAMPLE_PATH.exists():
        raise HTTPException(status_code=404, detail="sample_pages.json not found.")
    return load_sample_and_rank(db_path=DEFAULT_DB_PATH, sample_path=DEFAULT_SAMPLE_PATH)


@app.get("/api/stats", response_model=StatsResponse)
def get_stats() -> StatsResponse:
    """Return indexed page summaries, link graph metrics, and active configuration."""
    init_db(DEFAULT_DB_PATH)
    summaries, total_links, dangling_nodes, edges, dangling_urls = get_graph_stats_data(DEFAULT_DB_PATH)
    config = get_config(DEFAULT_DB_PATH)
    return StatsResponse(
        total_pages=len(summaries),
        total_links=total_links,
        dangling_nodes=dangling_nodes,
        config=config,
        pages=summaries,
        edges=edges,
        dangling_urls=dangling_urls,
    )


@app.get("/api/page", response_model=PageDetailResponse)
def read_page_detail(url: str = Query(..., min_length=1, description="Indexed webpage URL")) -> PageDetailResponse:
    """Return full stored webpage content, incoming/outgoing links, and textbook chapter sections."""
    init_db(DEFAULT_DB_PATH)
    result = get_page_with_links(url, db_path=DEFAULT_DB_PATH)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Page not found: {url}")

    page, inlinks, outlinks = result
    textbook = get_textbook_entry_for_page(
        url=page.url,
        title=page.title,
        headings=page.headings,
        body=page.body,
    )
    sections = (
        [TextbookSectionSchema(**sec) for sec in textbook["sections"]]
        if textbook is not None
        else []
    )
    return PageDetailResponse(
        id=page.id or 0,
        url=page.url,
        title=page.title or page.url,
        headings=page.headings,
        body=page.body,
        pagerank_score=page.pagerank_score,
        crawled_at=page.crawled_at,
        inlinks=inlinks,
        outlinks=outlinks,
        textbook_chapter=textbook["chapter"] if textbook else None,
        textbook_reference_url=textbook["reference_url"] if textbook else None,
        textbook_sections=sections,
    )


@app.get("/api/config", response_model=RankingConfig)
def read_config() -> RankingConfig:
    """Return active algorithm weights and teleportation probability."""
    return get_config(DEFAULT_DB_PATH)


@app.put("/api/config", response_model=RankingConfig)
def modify_config(config: RankingConfig) -> RankingConfig:
    """Update algorithm weights and teleportation probability."""
    try:
        return update_ranking_config(config, db_path=DEFAULT_DB_PATH)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/pages")
def remove_page(url: str = Query(..., min_length=1)) -> dict:
    """Delete an indexed webpage and recompute PageRank."""
    deleted = delete_page(url, db_path=DEFAULT_DB_PATH)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Page not found: {url}")
    recompute_pagerank(DEFAULT_DB_PATH)
    return {"deleted": url, "message": "Page deleted and PageRank updated."}


# Serve built React SPA assets (frontend/dist) and fallback routes cleanly.
DIST_DIR = FRONTEND_DIR / "dist"
ASSETS_DIR = DIST_DIR / "assets"
if ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")


def _serve_spa() -> FileResponse:
    dist_index = DIST_DIR / "index.html"
    if dist_index.exists():
        return FileResponse(dist_index)
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/")
def serve_index() -> FileResponse:
    """Serve the React search homepage."""
    return _serve_spa()


@app.get("/index.html")
def serve_index_html() -> FileResponse:
    """Serve the React app via /index.html."""
    return _serve_spa()


@app.get("/results")
@app.get("/results.html")
def serve_results() -> FileResponse:
    """Serve the React search results route."""
    return _serve_spa()


@app.get("/admin")
@app.get("/admin.html")
def serve_admin() -> FileResponse:
    """Serve the React crawler and ranking admin route."""
    return _serve_spa()


@app.get("/page")
@app.get("/page.html")
def serve_page_reader() -> FileResponse:
    """Serve the React textbook and webpage content reader route."""
    return _serve_spa()

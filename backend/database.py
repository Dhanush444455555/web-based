"""SQLite persistence layer for webpages, hyperlink graph edges, and ranking configuration."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from backend.models import LinkEdge, PageData, PageLinkRef, PageSummary, RankingConfig

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_BUNDLED_DB_PATH = PROJECT_ROOT / "data" / "search_engine.db"
if os.environ.get("SEARCH_ENGINE_DB"):
    DEFAULT_DB_PATH = Path(os.environ["SEARCH_ENGINE_DB"])
elif os.environ.get("VERCEL"):
    # Vercel Functions have a read-only bundle filesystem; only /tmp is writable.
    DEFAULT_DB_PATH = Path("/tmp/search_engine.db")
else:
    DEFAULT_DB_PATH = _BUNDLED_DB_PATH
DEFAULT_SAMPLE_PATH = PROJECT_ROOT / "data" / "sample_pages.json"

DEFAULT_CONFIG = RankingConfig()


def _utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ensure_seeded_tmp_db(db_path: Path) -> None:
    """Copy the bundled pre-seeded SQLite database into /tmp on Vercel if missing."""
    if (
        os.environ.get("VERCEL")
        and db_path == DEFAULT_DB_PATH
        and not db_path.exists()
        and _BUNDLED_DB_PATH.exists()
        and _BUNDLED_DB_PATH != db_path
    ):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(_BUNDLED_DB_PATH, db_path)


@contextmanager
def get_connection(db_path: Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection with row access and foreign keys enabled."""
    db_path = Path(db_path)
    _ensure_seeded_tmp_db(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create database tables and seed default ranking configuration if missing."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                headings TEXT NOT NULL DEFAULT '',
                body TEXT NOT NULL DEFAULT '',
                pagerank_score REAL NOT NULL DEFAULT 0.0,
                crawled_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_url TEXT NOT NULL,
                target_url TEXT NOT NULL,
                UNIQUE(source_url, target_url)
            );

            CREATE INDEX IF NOT EXISTS idx_links_source ON links(source_url);
            CREATE INDEX IF NOT EXISTS idx_links_target ON links(target_url);

            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        defaults = DEFAULT_CONFIG.model_dump()
        for key, value in defaults.items():
            conn.execute(
                "INSERT OR IGNORE INTO config (key, value) VALUES (?, ?)",
                (key, str(value)),
            )


def upsert_page(page: PageData, db_path: Path = DEFAULT_DB_PATH) -> int:
    """Insert or update a webpage record and return its row ID."""
    crawled_at = page.crawled_at or _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO pages (url, title, headings, body, pagerank_score, crawled_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                title = excluded.title,
                headings = excluded.headings,
                body = excluded.body,
                crawled_at = excluded.crawled_at
            """,
            (page.url, page.title, page.headings, page.body, page.pagerank_score, crawled_at),
        )
        row = conn.execute("SELECT id FROM pages WHERE url = ?", (page.url,)).fetchone()
        return int(row["id"])


def replace_outlinks(source_url: str, target_urls: List[str], db_path: Path = DEFAULT_DB_PATH) -> None:
    """Replace all outgoing hyperlink records for a given source URL."""
    unique_targets = list(dict.fromkeys(t for t in target_urls if t and t != source_url))
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM links WHERE source_url = ?", (source_url,))
        conn.executemany(
            "INSERT OR IGNORE INTO links (source_url, target_url) VALUES (?, ?)",
            [(source_url, target) for target in unique_targets],
        )


def get_all_pages(db_path: Path = DEFAULT_DB_PATH) -> List[PageData]:
    """Fetch all indexed webpages from SQLite."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, url, title, headings, body, pagerank_score, crawled_at FROM pages ORDER BY id ASC"
        ).fetchall()
    return [
        PageData(
            id=int(row["id"]),
            url=row["url"],
            title=row["title"],
            headings=row["headings"],
            body=row["body"],
            pagerank_score=float(row["pagerank_score"]),
            crawled_at=row["crawled_at"],
        )
        for row in rows
    ]


def get_all_links(db_path: Path = DEFAULT_DB_PATH) -> List[Tuple[str, str]]:
    """Fetch all directed hyperlink edges (source_url, target_url) from SQLite."""
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT source_url, target_url FROM links").fetchall()
    return [(row["source_url"], row["target_url"]) for row in rows]


def update_pagerank_scores(scores: Dict[str, float], db_path: Path = DEFAULT_DB_PATH) -> None:
    """Persist computed PageRank scores for every webpage in SQLite."""
    with get_connection(db_path) as conn:
        conn.executemany(
            "UPDATE pages SET pagerank_score = ? WHERE url = ?",
            [(float(score), url) for url, score in scores.items()],
        )


def get_config(db_path: Path = DEFAULT_DB_PATH) -> RankingConfig:
    """Load ranking configuration from SQLite, falling back to textbook defaults."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT key, value FROM config").fetchall()
    raw = {row["key"]: float(row["value"]) for row in rows}
    defaults = DEFAULT_CONFIG.model_dump()
    merged = {k: raw.get(k, defaults[k]) for k in defaults}
    return RankingConfig(**merged)


def save_config(config: RankingConfig, db_path: Path = DEFAULT_DB_PATH) -> RankingConfig:
    """Persist updated ranking configuration to SQLite."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        for key, value in config.model_dump().items():
            conn.execute(
                """
                INSERT INTO config (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, str(value)),
            )
    return get_config(db_path)


def clear_database(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Remove all pages and links while preserving schema and config."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM links")
        conn.execute("DELETE FROM pages")


def delete_page(url: str, db_path: Path = DEFAULT_DB_PATH) -> bool:
    """Delete a single page and its associated outgoing/incoming links."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM pages WHERE url = ?", (url,))
        conn.execute("DELETE FROM links WHERE source_url = ? OR target_url = ?", (url, url))
        return cursor.rowcount > 0


def get_graph_stats_data(
    db_path: Path = DEFAULT_DB_PATH,
) -> Tuple[List[PageSummary], int, int, List[LinkEdge], List[str]]:
    """Return page summaries, edge count, dangling node count, edge list, and dangling URLs."""
    pages = get_all_pages(db_path)
    links = get_all_links(db_path)
    title_by_url: Dict[str, str] = {p.url: (p.title or p.url) for p in pages}
    known_urls = set(title_by_url)

    inlinks: Dict[str, int] = {u: 0 for u in known_urls}
    outlinks: Dict[str, int] = {u: 0 for u in known_urls}
    edges: List[LinkEdge] = []
    for src, dst in links:
        if src in known_urls and dst in known_urls and src != dst:
            outlinks[src] += 1
            inlinks[dst] += 1
            edges.append(
                LinkEdge(
                    source_url=src,
                    source_title=title_by_url[src],
                    target_url=dst,
                    target_title=title_by_url[dst],
                )
            )

    sorted_pages = sorted(pages, key=lambda item: item.pagerank_score, reverse=True)
    dangling_urls = [p.url for p in sorted_pages if outlinks[p.url] == 0]
    summaries = [
        PageSummary(
            id=p.id or 0,
            url=p.url,
            title=p.title or p.url,
            headings=p.headings,
            snippet=(p.body[:180] + "...") if len(p.body) > 180 else p.body,
            pagerank_score=p.pagerank_score,
            inlink_count=inlinks[p.url],
            outlink_count=outlinks[p.url],
            crawled_at=p.crawled_at,
        )
        for p in sorted_pages
    ]
    return summaries, len(edges), len(dangling_urls), edges, dangling_urls


def get_page_summaries(db_path: Path = DEFAULT_DB_PATH) -> Tuple[List[PageSummary], int, int]:
    """Return page summaries ordered by PageRank descending, plus total link and dangling node counts."""
    summaries, valid_edges, dangling_nodes, _, _ = get_graph_stats_data(db_path)
    return summaries, valid_edges, dangling_nodes


def get_page_with_links(
    url: str, db_path: Path = DEFAULT_DB_PATH
) -> Optional[Tuple[PageData, List[PageLinkRef], List[PageLinkRef]]]:
    """Return a single stored page along with its incoming and outgoing link references."""
    pages = get_all_pages(db_path)
    by_url = {p.url: p for p in pages}
    target_page = by_url.get(url)
    if target_page is None:
        return None

    links = get_all_links(db_path)
    inlinks: List[PageLinkRef] = []
    outlinks: List[PageLinkRef] = []
    for src, dst in links:
        if dst == url and src != url:
            src_page = by_url.get(src)
            inlinks.append(
                PageLinkRef(
                    url=src,
                    title=(src_page.title or src) if src_page else src,
                    indexed=src_page is not None,
                )
            )
        if src == url and dst != url:
            dst_page = by_url.get(dst)
            outlinks.append(
                PageLinkRef(
                    url=dst,
                    title=(dst_page.title or dst) if dst_page else dst,
                    indexed=dst_page is not None,
                )
            )
    return target_page, inlinks, outlinks


def load_sample_dataset(
    sample_path: Path = DEFAULT_SAMPLE_PATH,
    db_path: Path = DEFAULT_DB_PATH,
    replace_existing: bool = True,
) -> Tuple[int, int]:
    """Load the interconnected sample webpage dataset JSON into SQLite."""
    init_db(db_path)
    if replace_existing:
        clear_database(db_path)

    payload = json.loads(Path(sample_path).read_text(encoding="utf-8"))
    pages_data = payload.get("pages", [])
    total_links = 0

    for entry in pages_data:
        page = PageData(
            url=entry["url"],
            title=entry.get("title", ""),
            headings=entry.get("headings", ""),
            body=entry.get("body", ""),
            crawled_at=_utc_now_iso(),
        )
        upsert_page(page, db_path)
        links = entry.get("links", [])
        replace_outlinks(page.url, links, db_path)
        total_links += len(set(l for l in links if l != page.url))

    return len(pages_data), total_links

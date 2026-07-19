import os
import time
from typing import Literal

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse

from hn_crawler import fetch_entries, log_request
from hn_crawler.crawler import HN_URL, HNEntry
from hn_crawler.filters import filter_by_words, sort_entries

app = FastAPI(title="HN Crawler API", description="Scrapes and filters Hacker News entries.")

_CRAWL_URL = os.getenv("HN_URL", HN_URL)
_CACHE_TTL = int(os.getenv("CACHE_TTL", "300"))
_cache: dict = {"entries": None, "expires_at": 0.0, "crawl_duration_ms": 0}


def _get_entries() -> tuple[list[HNEntry], int]:
    now = time.monotonic()
    if _cache["entries"] is None or now >= _cache["expires_at"]:
        t0 = time.monotonic()
        _cache["entries"] = fetch_entries(_CRAWL_URL)
        _cache["crawl_duration_ms"] = int((time.monotonic() - t0) * 1000)
        _cache["expires_at"] = time.monotonic() + _CACHE_TTL
    return _cache["entries"], _cache["crawl_duration_ms"]


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse("static/index.html")


@app.get("/api/entries")
def get_entries(
    op: Literal["lt", "lte", "eq", "gte", "gt", "none"] = "none",
    words: int = Query(default=5, ge=1, description="Word count threshold"),
    sort: Literal["rank", "title", "points", "comments"] = "rank",
    order: Literal["asc", "desc"] = "asc",
) -> dict:
    entries, crawl_duration_ms = _get_entries()
    filtered = filter_by_words(entries, op, words)
    result = sort_entries(filtered, sort, order)

    log_request(
        filter_applied=f"{op}:{words}:{sort}:{order}",
        entries_returned=len(result),
        crawl_url=_CRAWL_URL,
        crawl_duration_ms=crawl_duration_ms,
        db_path=os.getenv("HN_DB_PATH", "usage.db"),
    )

    return {
        "entries": [
            {"rank": e.rank, "title": e.title, "points": e.points, "comments": e.comments}
            for e in result
        ],
        "total": len(entries),
        "filtered": len(result),
    }

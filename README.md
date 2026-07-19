# HN Crawler

Scrapes the first 30 entries from [Hacker News](https://news.ycombinator.com/) and filters them by title length.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Requires Python 3.10+.

## Configuration

Copy `.env.example` to `.env` and adjust as needed:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `HN_URL` | `https://news.ycombinator.com/` | URL to crawl |
| `CACHE_TTL` | `300` | Entry cache lifetime in seconds (web server only) |
| `HN_DB_PATH` | `usage.db` | SQLite database file path (web server only) |

## Usage

### CLI

```bash
python main.py                  # fetch 30 entries, no filter
python main.py --filter long    # titles >5 words, sorted by comments desc
python main.py --filter short   # titles <=5 words, sorted by points desc
```

Output format: `rank. [Xpts | Yc] Title`

### Web server

```bash
uvicorn api:app --env-file .env --reload
```

Open http://localhost:8000 — interactive table with sortable columns and word-count filter.

API docs at http://localhost:8000/docs.

**`GET /api/entries`** query params:

| Param | Values | Default |
|---|---|---|
| `op` | `lt \| lte \| eq \| gte \| gt \| none` | `none` |
| `words` | integer ≥ 1 | `5` |
| `sort` | `rank \| title \| points \| comments` | `rank` |
| `order` | `asc \| desc` | `asc` |

Every request appends one row to `usage.db` (created on first run).

## Tests

```bash
pytest
```

Tests are fully offline — no network calls. A synthetic 30-entry HTML fixture covers parsing,
filtering, and storage.

## Design

| Module | Responsibility |
|---|---|
| `hn_crawler/crawler.py` | `HNEntry` dataclass + `fetch_entries()` + `parse()` |
| `hn_crawler/filters.py` | `word_count()`, `filter_long_titles()`, `filter_short_titles()`, `filter_by_words()`, `sort_entries()` |
| `hn_crawler/storage.py` | SQLite usage log, lazy init |
| `main.py` | CLI (`--filter long\|short`) |
| `api.py` | FastAPI app — `GET /api/entries`, 5-min in-memory cache |
| `static/index.html` | Vanilla JS frontend — sortable table, word-count filter |

**Word count rule**: split on spaces, skip tokens with no alphanumeric chars.
`"This is - a self-explained example"` → 5 words (`"-"` excluded, `"self-explained"` = 1 word).

**Storage schema**: `usage_log(id, requested_at, filter_applied, entries_returned, crawl_url, crawl_duration_ms)`

`crawl_duration_ms` tracks network fetch time per run (filter computation is O(n) and negligible).

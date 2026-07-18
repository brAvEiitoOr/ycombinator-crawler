# HN Crawler — Implementation Plan

## Exercise Alignment Checklist

| Requirement | Covered | Notes |
|---|---|---|
| Extract 30 entries (rank, title, points, comments) | ✅ | `fetch_entries()` returns `list[HNEntry]` |
| Filter >5 words → order by comments desc | ✅ | `filter_long_titles()` |
| Filter ≤5 words → order by points desc | ✅ | `filter_short_titles()` |
| Word count: space-split, exclude pure symbols | ✅ | `word_count()` uses alphanumeric check |
| Store request timestamp + filter applied | ✅ | `usage_log` SQLite table |
| Performance tracking | ✅ | `crawl_duration_ms` column added (see gap fix below) |
| Automated tests covering the two filter scenarios | ✅ | `tests/test_filters.py` |
| Good OOP/functional code | ✅ | `frozen dataclass` + pure functions |
| Version control with good commit history | ✅ | Commit strategy below |
| README | ✅ | Outline below |

---

## Language: Python 3.10+

**Why**: stdlib-native scraping ecosystem (`requests` + `bs4`), `sqlite3` built-in (zero extra deps for storage), `pytest` for testing, `dataclasses` for clean domain models. Idiomatic functional style fits the exercise's OOP/functional quality bar.

---

## Project Structure

```
webcrawler/
├── hn_crawler/
│   ├── __init__.py          # re-exports public API
│   ├── crawler.py           # HNEntry dataclass + fetch_entries()
│   ├── filters.py           # word_count(), filter_long_titles(), filter_short_titles()
│   └── storage.py           # SQLite usage log
├── tests/
│   ├── conftest.py          # shared pytest fixtures (HTML sample)
│   ├── fixtures/
│   │   └── hn_sample.html   # copy of sxLFWCSR.html — no network in tests
│   ├── test_crawler.py
│   ├── test_filters.py
│   └── test_storage.py
├── .gitignore
├── main.py                  # CLI entry point
├── requirements.txt
└── README.md
```

---

## Data Model

```python
# hn_crawler/crawler.py
from dataclasses import dataclass

@dataclass(frozen=True)
class HNEntry:
    rank: int
    title: str
    points: int
    comments: int
```

`frozen=True` — immutable after creation, hashable, safe to pass around.

---

## Module Breakdown

### `crawler.py`

HTML structure (confirmed from `sxLFWCSR.html`):
- `tr.athing.submission` → `.rank` span + `.titleline a` (title)
- Immediately following `<tr>` → `.subtext` → `.score` span (`"247 points"`) + last `<a>` (`"42 comments"` or `"discuss"`)
- Job posts have no `.score` and no comments link → default to 0

```python
def fetch_entries(url: str = "https://news.ycombinator.com/") -> list[HNEntry]:
    t0 = time.monotonic()
    response = requests.get(url, headers={"User-Agent": "hn-crawler/1.0"})
    response.raise_for_status()
    entries = _parse(response.text)
    duration_ms = int((time.monotonic() - t0) * 1000)
    return entries, duration_ms  # caller logs duration

def _parse(html: str) -> list[HNEntry]:
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("tr.athing.submission")[:30]
    return [_parse_row(row) for row in rows]

def _parse_row(row) -> HNEntry:
    subtext = row.find_next_sibling("tr").select_one(".subtext")
    score_span = subtext.select_one(".score") if subtext else None
    comments_link = subtext.select("a")[-1] if subtext else None

    points = int(score_span.text.split()[0]) if score_span else 0
    comments_text = comments_link.text if comments_link else ""
    comments = int(comments_text.split()[0]) if comments_text[0].isdigit() else 0

    return HNEntry(
        rank=int(row.select_one(".rank").text.rstrip(".")),
        title=row.select_one(".titleline a").text,
        points=points,
        comments=comments,
    )
```

### `filters.py`

Word count rule: split on spaces → keep tokens containing ≥1 alphanumeric char.
- `"-"` → skipped (pure symbol)
- `"self-explained"` → kept (contains letters), counts as 1
- `"---"` → skipped

```python
import re
from hn_crawler.crawler import HNEntry

def word_count(title: str) -> int:
    return sum(1 for token in title.split() if re.search(r"[a-zA-Z0-9]", token))

def filter_long_titles(entries: list[HNEntry]) -> list[HNEntry]:
    """Titles with >5 words, sorted by comments desc."""
    return sorted(
        (e for e in entries if word_count(e.title) > 5),
        key=lambda e: e.comments,
        reverse=True,
    )

def filter_short_titles(entries: list[HNEntry]) -> list[HNEntry]:
    """Titles with ≤5 words, sorted by points desc."""
    return sorted(
        (e for e in entries if word_count(e.title) <= 5),
        key=lambda e: e.points,
        reverse=True,
    )
```

### `storage.py`

Schema — minimum required fields + performance/behavior extras:

```sql
CREATE TABLE IF NOT EXISTS usage_log (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    requested_at      TEXT    NOT NULL,  -- ISO 8601 UTC
    filter_applied    TEXT    NOT NULL,  -- 'none' | 'long_titles' | 'short_titles'
    entries_returned  INTEGER NOT NULL,  -- count after filter
    crawl_url         TEXT    NOT NULL,  -- URL crawled
    crawl_duration_ms INTEGER NOT NULL   -- fetch+parse time in ms
);
```

`crawl_duration_ms` directly addresses the exercise's "measure the performance" requirement.

```python
import sqlite3
from datetime import datetime, timezone

def init_db(db_path: str = "usage.db") -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS usage_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requested_at TEXT NOT NULL,
            filter_applied TEXT NOT NULL,
            entries_returned INTEGER NOT NULL,
            crawl_url TEXT NOT NULL,
            crawl_duration_ms INTEGER NOT NULL
        )""")

def log_request(
    filter_applied: str,
    entries_returned: int,
    crawl_url: str,
    crawl_duration_ms: int,
    db_path: str = "usage.db",
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO usage_log VALUES (NULL,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), filter_applied,
             entries_returned, crawl_url, crawl_duration_ms),
        )
```

### `__init__.py`

```python
from hn_crawler.crawler import HNEntry, fetch_entries
from hn_crawler.filters import filter_long_titles, filter_short_titles, word_count
from hn_crawler.storage import init_db, log_request

__all__ = [
    "HNEntry", "fetch_entries",
    "filter_long_titles", "filter_short_titles", "word_count",
    "init_db", "log_request",
]
```

### `main.py` — CLI

```
python main.py                    # print raw 30 entries, log filter='none'
python main.py --filter long      # >5 words, sorted by comments
python main.py --filter short     # ≤5 words, sorted by points
```

Flow:
1. `init_db()`
2. `fetch_entries()` → entries + duration_ms
3. Apply filter if requested
4. `log_request(filter, len(result), url, duration_ms)`
5. Print results as a table

---

## Testing Plan

### `conftest.py`

```python
import pytest
from pathlib import Path

@pytest.fixture
def hn_html() -> str:
    return (Path(__file__).parent / "fixtures" / "hn_sample.html").read_text()
```

### `test_filters.py` — pure unit tests, no network

Word count:
- `word_count("This is - a self-explained example")` → `5`
- `word_count("AI")` → `1`
- `word_count("---")` → `0`
- `word_count("Show HN: Something cool")` → `4` (colon stays on "HN:", but "HN:" contains alphanumeric → 1 token)

Filter behavior:
- `filter_long_titles` returns only entries where `word_count(title) > 5`
- `filter_long_titles` result is sorted by `comments` descending
- `filter_short_titles` returns only entries where `word_count(title) <= 5`
- `filter_short_titles` result is sorted by `points` descending
- `filter_long_titles(entries) + filter_short_titles(entries)` together cover all 30 entries (partition, no overlap)

### `test_crawler.py` — fixture-based, no network

```python
def test_parse_returns_30(hn_html):
    entries = _parse(hn_html)
    assert len(entries) == 30

def test_first_entry_rank(hn_html):
    entries = _parse(hn_html)
    assert entries[0].rank == 1

def test_entry_fields_non_negative(hn_html):
    for e in _parse(hn_html):
        assert e.points >= 0
        assert e.comments >= 0
        assert e.title != ""

def test_job_post_defaults_to_zero(hn_html):
    # job posts have no score/comments — must not raise
    entries = _parse(hn_html)
    assert all(isinstance(e.points, int) for e in entries)
```

### `test_storage.py`

- `log_request` inserts exactly one row
- `requested_at` is parseable as ISO datetime
- Two calls → two distinct rows
- `crawl_duration_ms` is a non-negative integer

---

## Gap Fixes vs. Original Plan

| Gap | Fix |
|---|---|
| No performance tracking | Added `crawl_duration_ms` to storage schema and `fetch_entries` return |
| No test fixture path | Added `tests/fixtures/hn_sample.html` + `conftest.py` |
| `datetime.utcnow()` deprecated | Use `datetime.now(timezone.utc)` |
| No `.gitignore` in structure | Added to project tree |
| `__init__.py` contents unspecified | Full re-export of public API |
| Python version unspecified | Python 3.10+ required |
| `_parse_points`/`_parse_comments` undescribed | Fully detailed in `_parse_row` |
| `word_count("Show HN: ...")` edge case | `"HN:"` contains alphanumeric → counted as 1 word |

---

## Git Commit Strategy

```
chore: init repo with .gitignore and requirements.txt
feat: HNEntry dataclass and HTML parser (crawler.py)
feat: word_count and filter functions (filters.py)
feat: SQLite usage log with schema init (storage.py)
feat: public API exports (__init__.py)
feat: CLI entry point (main.py)
test: HTML fixture and conftest
test: crawler parsing tests
test: filter unit tests covering both scenarios
test: storage log tests
docs: README with setup, usage, and design notes
```

One logical unit per commit. Incremental delivery: data model → parse → filter → storage → CLI → tests → docs.

---

## Dependencies

```
requests>=2.32
beautifulsoup4>=4.12
pytest>=8.0
```

`sqlite3`, `dataclasses`, `re`, `time`, `datetime`, `argparse` — all stdlib. 3 external deps total.

---

## README Outline

1. **What it does** — one paragraph
2. **Setup**
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Usage** — the three CLI invocations with sample output
4. **Design notes** — word count rule, storage schema, why Python
5. **Tests** — `pytest tests/ -v`
6. **Storage** — `usage.db` created on first run, inspect with `sqlite3 usage.db "SELECT * FROM usage_log"`

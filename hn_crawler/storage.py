import sqlite3
from datetime import datetime, timezone

_CREATE = """
CREATE TABLE IF NOT EXISTS usage_log (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    requested_at      TEXT    NOT NULL,
    filter_applied    TEXT    NOT NULL,
    entries_returned  INTEGER NOT NULL,
    crawl_url         TEXT    NOT NULL,
    crawl_duration_ms INTEGER NOT NULL
)
"""


def log_request(
    *,
    filter_applied: str,
    entries_returned: int,
    crawl_url: str,
    crawl_duration_ms: int,
    db_path: str = "usage.db",
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(_CREATE)
        conn.execute(
            """INSERT INTO usage_log
               (requested_at, filter_applied, entries_returned, crawl_url, crawl_duration_ms)
               VALUES (?, ?, ?, ?, ?)""",
            (
                datetime.now(timezone.utc).isoformat(),
                filter_applied,
                entries_returned,
                crawl_url,
                crawl_duration_ms,
            ),
        )

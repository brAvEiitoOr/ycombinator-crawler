import sqlite3
from datetime import datetime

import pytest

from hn_crawler.storage import log_request


@pytest.fixture
def db_path(tmp_path) -> str:
    return str(tmp_path / "test_usage.db")


def _all_rows(db_path: str) -> list:
    with sqlite3.connect(db_path) as conn:
        return conn.execute("SELECT * FROM usage_log").fetchall()


def test_log_creates_one_row(db_path):
    log_request(filter_applied="none", entries_returned=30,
                crawl_url="https://news.ycombinator.com/", crawl_duration_ms=250, db_path=db_path)
    assert len(_all_rows(db_path)) == 1


def test_log_filter_applied_stored(db_path):
    log_request(filter_applied="long_titles", entries_returned=18,
                crawl_url="https://news.ycombinator.com/", crawl_duration_ms=300, db_path=db_path)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT filter_applied FROM usage_log").fetchone()
    assert row[0] == "long_titles"


def test_log_requested_at_is_valid_iso(db_path):
    log_request(filter_applied="short_titles", entries_returned=12,
                crawl_url="https://news.ycombinator.com/", crawl_duration_ms=200, db_path=db_path)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT requested_at FROM usage_log").fetchone()
    datetime.fromisoformat(row[0])  # raises if invalid


def test_log_multiple_calls_produce_multiple_rows(db_path):
    for _ in range(3):
        log_request(filter_applied="none", entries_returned=30,
                    crawl_url="https://news.ycombinator.com/", crawl_duration_ms=100, db_path=db_path)
    assert len(_all_rows(db_path)) == 3


def test_log_duration_stored(db_path):
    log_request(filter_applied="none", entries_returned=30,
                crawl_url="https://news.ycombinator.com/", crawl_duration_ms=999, db_path=db_path)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT crawl_duration_ms FROM usage_log").fetchone()
    assert row[0] == 999

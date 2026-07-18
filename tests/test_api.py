from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

import api as api_module
from api import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def setup(parsed_entries, tmp_path, monkeypatch):
    monkeypatch.setenv("HN_DB_PATH", str(tmp_path / "test.db"))
    with patch.object(api_module, "_get_entries", return_value=(list(parsed_entries), 250)):
        yield


# ---------------------------------------------------------------------------
# Basic response shape
# ---------------------------------------------------------------------------

def test_get_entries_returns_200(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries")
    assert resp.status_code == 200


def test_get_entries_total_and_filtered(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries")
    data = resp.json()
    assert data["total"] == 30
    assert data["filtered"] == 30
    assert len(data["entries"]) == 30


def test_entry_has_required_fields(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries")
    entry = resp.json()["entries"][0]
    assert set(entry.keys()) == {"rank", "title", "points", "comments"}


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------

def test_filter_gt_5_words(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?op=gt&words=5")
    data = resp.json()
    assert data["filtered"] == 20
    assert data["total"] == 30


def test_filter_lte_5_words(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?op=lte&words=5")
    data = resp.json()
    assert data["filtered"] == 10


def test_filter_none_returns_all(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?op=none")
    assert resp.json()["filtered"] == 30


# ---------------------------------------------------------------------------
# Sorting
# ---------------------------------------------------------------------------

def test_sort_by_comments_desc(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?sort=comments&order=desc")
    comments = [e["comments"] for e in resp.json()["entries"]]
    assert comments == sorted(comments, reverse=True)


def test_sort_by_points_asc(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?sort=points&order=asc")
    points = [e["points"] for e in resp.json()["entries"]]
    assert points == sorted(points)


# ---------------------------------------------------------------------------
# Exercise scenarios
# ---------------------------------------------------------------------------

def test_exercise_scenario_long_titles(client):
    """Filter 1: >5 words, sorted by comments desc."""
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?op=gt&words=5&sort=comments&order=desc")
    data = resp.json()
    assert data["filtered"] == 20
    comments = [e["comments"] for e in data["entries"]]
    assert comments == sorted(comments, reverse=True)


def test_exercise_scenario_short_titles(client):
    """Filter 2: <=5 words, sorted by points desc."""
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?op=lte&words=5&sort=points&order=desc")
    data = resp.json()
    assert data["filtered"] == 10
    points = [e["points"] for e in data["entries"]]
    assert points == sorted(points, reverse=True)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def test_invalid_op_returns_422(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?op=invalid")
    assert resp.status_code == 422


def test_words_zero_returns_422(client):
    with patch.object(api_module, "log_request"):
        resp = client.get("/api/entries?words=0")
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Usage logging
# ---------------------------------------------------------------------------

def test_log_called_on_each_request(client):
    with patch.object(api_module, "log_request") as mock_log:
        client.get("/api/entries")
        client.get("/api/entries?op=gt&words=5")
    assert mock_log.call_count == 2

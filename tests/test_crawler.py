from hn_crawler.crawler import HNEntry, parse


def test_parse_returns_30_entries(hn_html):
    assert len(parse(hn_html)) == 30


def test_ranks_are_sequential(parsed_entries):
    assert [e.rank for e in parsed_entries] == list(range(1, 31))


def test_all_titles_non_empty(parsed_entries):
    assert all(e.title for e in parsed_entries)


def test_points_and_comments_non_negative(parsed_entries):
    assert all(e.points >= 0 and e.comments >= 0 for e in parsed_entries)


def test_known_first_entry(parsed_entries):
    first = parsed_entries[0]
    assert first.rank == 1
    assert first.title == "GPT-5.6 used a prompt to close a 30-year gap in convex optimization"
    assert first.points == 247
    assert first.comments == 150


def test_entry_is_frozen_dataclass(parsed_entries):
    import pytest as _pytest
    with _pytest.raises(Exception):
        parsed_entries[0].rank = 99  # type: ignore[misc]

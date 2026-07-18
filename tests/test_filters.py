import pytest

from hn_crawler.crawler import HNEntry
from hn_crawler.filters import filter_long_titles, filter_short_titles, word_count


# ---------------------------------------------------------------------------
# word_count
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("title,expected", [
    ("This is - a self-explained example", 5),
    ("AI", 1),
    ("---", 0),
    ("", 0),
    ("Show HN: My project", 4),
    ("one two three four five six", 6),
    ("one two three four five", 5),
    ("Git", 1),
    ("Python 4.0 is officially announced", 5),
])
def test_word_count(title, expected):
    assert word_count(title) == expected


# ---------------------------------------------------------------------------
# shared fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def entries() -> list[HNEntry]:
    return [
        HNEntry(rank=1, title="one two three four five six", points=100, comments=50),   # 6 words → long
        HNEntry(rank=2, title="one two three four five", points=200, comments=10),        # 5 words → short
        HNEntry(rank=3, title="short title here", points=50, comments=80),               # 3 words → short
        HNEntry(rank=4, title="another long title with many words today", points=300, comments=20),  # 7 words → long
    ]


# ---------------------------------------------------------------------------
# filter_long_titles
# ---------------------------------------------------------------------------

def test_filter_long_only_gt5(entries):
    result = filter_long_titles(entries)
    assert all(word_count(e.title) > 5 for e in result)


def test_filter_long_sorted_by_comments_desc(entries):
    result = filter_long_titles(entries)
    comments = [e.comments for e in result]
    assert comments == sorted(comments, reverse=True)


def test_filter_long_excludes_le5_word_titles(entries):
    result = filter_long_titles(entries)
    ranks = {e.rank for e in result}
    assert 2 not in ranks
    assert 3 not in ranks


def test_filter_long_on_fixture(parsed_entries):
    result = filter_long_titles(parsed_entries)
    assert all(word_count(e.title) > 5 for e in result)
    comments = [e.comments for e in result]
    assert comments == sorted(comments, reverse=True)
    assert len(result) == 20


# ---------------------------------------------------------------------------
# filter_short_titles
# ---------------------------------------------------------------------------

def test_filter_short_only_le5(entries):
    result = filter_short_titles(entries)
    assert all(word_count(e.title) <= 5 for e in result)


def test_filter_short_sorted_by_points_desc(entries):
    result = filter_short_titles(entries)
    points = [e.points for e in result]
    assert points == sorted(points, reverse=True)


def test_filter_short_excludes_gt5_word_titles(entries):
    result = filter_short_titles(entries)
    ranks = {e.rank for e in result}
    assert 1 not in ranks
    assert 4 not in ranks


def test_filter_short_on_fixture(parsed_entries):
    result = filter_short_titles(parsed_entries)
    assert all(word_count(e.title) <= 5 for e in result)
    points = [e.points for e in result]
    assert points == sorted(points, reverse=True)
    assert len(result) == 10


# ---------------------------------------------------------------------------
# disjoint + complete coverage
# ---------------------------------------------------------------------------

def test_filters_partition_all_entries(entries):
    long_ranks = {e.rank for e in filter_long_titles(entries)}
    short_ranks = {e.rank for e in filter_short_titles(entries)}
    all_ranks = {e.rank for e in entries}
    assert long_ranks & short_ranks == set()
    assert long_ranks | short_ranks == all_ranks


def test_filters_partition_fixture(parsed_entries):
    long_ranks = {e.rank for e in filter_long_titles(parsed_entries)}
    short_ranks = {e.rank for e in filter_short_titles(parsed_entries)}
    all_ranks = {e.rank for e in parsed_entries}
    assert long_ranks & short_ranks == set()
    assert long_ranks | short_ranks == all_ranks


# ---------------------------------------------------------------------------
# filter_by_words
# ---------------------------------------------------------------------------

from hn_crawler.filters import filter_by_words, sort_entries  # noqa: E402


def test_filter_by_words_gt_matches_long_titles(parsed_entries):
    result = {e.rank for e in filter_by_words(parsed_entries, "gt", 5)}
    expected = {e.rank for e in filter_long_titles(parsed_entries)}
    assert result == expected


def test_filter_by_words_lte_matches_short_titles(parsed_entries):
    result = {e.rank for e in filter_by_words(parsed_entries, "lte", 5)}
    expected = {e.rank for e in filter_short_titles(parsed_entries)}
    assert result == expected


def test_filter_by_words_eq(entries):
    from hn_crawler.filters import word_count
    result = filter_by_words(entries, "eq", 5)
    assert all(word_count(e.title) == 5 for e in result)


def test_filter_by_words_none_returns_all(entries):
    assert len(filter_by_words(entries, "none", 5)) == len(entries)


def test_filter_by_words_unknown_op_returns_all(entries):
    assert len(filter_by_words(entries, "invalid", 5)) == len(entries)


def test_filter_by_words_lt(entries):
    from hn_crawler.filters import word_count
    result = filter_by_words(entries, "lt", 5)
    assert all(word_count(e.title) < 5 for e in result)


def test_filter_by_words_gte(entries):
    from hn_crawler.filters import word_count
    result = filter_by_words(entries, "gte", 5)
    assert all(word_count(e.title) >= 5 for e in result)


# ---------------------------------------------------------------------------
# sort_entries
# ---------------------------------------------------------------------------

def test_sort_by_comments_desc(entries):
    result = sort_entries(entries, "comments", "desc")
    comments = [e.comments for e in result]
    assert comments == sorted(comments, reverse=True)


def test_sort_by_points_asc(entries):
    result = sort_entries(entries, "points", "asc")
    points = [e.points for e in result]
    assert points == sorted(points)


def test_sort_by_title_asc(entries):
    result = sort_entries(entries, "title", "asc")
    titles = [e.title.lower() for e in result]
    assert titles == sorted(titles)


def test_sort_by_rank_asc(entries):
    result = sort_entries(entries, "rank", "asc")
    ranks = [e.rank for e in result]
    assert ranks == sorted(ranks)


def test_sort_unknown_column_falls_back_to_rank(entries):
    result = sort_entries(entries, "unknown", "asc")
    ranks = [e.rank for e in result]
    assert ranks == sorted(ranks)

import re

from .crawler import HNEntry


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
    """Titles with <=5 words, sorted by points desc."""
    return sorted(
        (e for e in entries if word_count(e.title) <= 5),
        key=lambda e: e.points,
        reverse=True,
    )


_OPS = {
    "lt":  lambda n, w: n < w,
    "lte": lambda n, w: n <= w,
    "eq":  lambda n, w: n == w,
    "gte": lambda n, w: n >= w,
    "gt":  lambda n, w: n > w,
}


def filter_by_words(entries: list[HNEntry], op: str, words: int) -> list[HNEntry]:
    """Filter by word count comparison. Unknown/missing op returns all entries."""
    pred = _OPS.get(op)
    if pred is None:
        return list(entries)
    return [e for e in entries if pred(word_count(e.title), words)]


_SORT_KEYS = {
    "rank":     lambda e: e.rank,
    "title":    lambda e: e.title.lower(),
    "points":   lambda e: e.points,
    "comments": lambda e: e.comments,
}


def sort_entries(entries: list[HNEntry], column: str, order: str) -> list[HNEntry]:
    """Sort by any HNEntry field. Unknown column falls back to rank."""
    key = _SORT_KEYS.get(column, lambda e: e.rank)
    return sorted(entries, key=key, reverse=(order == "desc"))

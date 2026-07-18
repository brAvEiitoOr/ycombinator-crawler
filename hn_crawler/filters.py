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

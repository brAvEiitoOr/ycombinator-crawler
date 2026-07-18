from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup

HN_URL = "https://news.ycombinator.com/"


@dataclass(frozen=True)
class HNEntry:
    rank: int
    title: str
    points: int
    comments: int


def fetch_entries(url: str = HN_URL) -> list[HNEntry]:
    response = requests.get(url, headers={"User-Agent": "hn-crawler/1.0"}, timeout=10)
    response.raise_for_status()
    return parse(response.text)


def parse(html: str) -> list[HNEntry]:
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("tr.athing.submission")[:30]
    return [_parse_row(row) for row in rows]


def _parse_row(row) -> HNEntry:
    subtext_row = row.find_next_sibling("tr")
    subtext = subtext_row.select_one(".subtext") if subtext_row else None
    return HNEntry(
        rank=int(row.select_one(".rank").text.rstrip(".")),
        title=row.select_one(".titleline a").text,
        points=_parse_points(subtext),
        comments=_parse_comments(subtext),
    )


def _parse_points(subtext) -> int:
    score = subtext.select_one(".score") if subtext else None
    return int(score.text.split()[0]) if score else 0


def _parse_comments(subtext) -> int:
    if not subtext:
        return 0
    links = subtext.select("a")
    if not links:
        return 0
    last = links[-1].text
    return int(last.split()[0]) if "comment" in last else 0

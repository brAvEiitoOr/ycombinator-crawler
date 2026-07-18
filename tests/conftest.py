from pathlib import Path

import pytest

from hn_crawler.crawler import HNEntry, parse


@pytest.fixture(scope="session")
def hn_html() -> str:
    return (Path(__file__).parent / "fixtures" / "hn_sample.html").read_text()


@pytest.fixture(scope="session")
def parsed_entries(hn_html) -> list[HNEntry]:
    return parse(hn_html)

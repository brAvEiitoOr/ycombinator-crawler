import argparse
import time

from hn_crawler import fetch_entries, filter_long_titles, filter_short_titles, log_request
from hn_crawler.crawler import HN_URL, HNEntry

FILTERS = {
    "long": ("long_titles", filter_long_titles),
    "short": ("short_titles", filter_short_titles),
}


def _print_entries(entries: list[HNEntry]) -> None:
    for e in entries:
        print(f"{e.rank:>2}. [{e.points}pts | {e.comments}c] {e.title}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Hacker News crawler")
    parser.add_argument(
        "--filter",
        choices=["long", "short"],
        default=None,
        help="long: >5 words sorted by comments desc | short: <=5 words sorted by points desc",
    )
    args = parser.parse_args()

    t0 = time.monotonic()
    entries = fetch_entries(HN_URL)
    crawl_duration_ms = int((time.monotonic() - t0) * 1000)

    if args.filter:
        filter_name, filter_fn = FILTERS[args.filter]
        result = filter_fn(entries)
    else:
        filter_name = "none"
        result = entries

    log_request(
        filter_applied=filter_name,
        entries_returned=len(result),
        crawl_url=HN_URL,
        crawl_duration_ms=crawl_duration_ms,
    )

    _print_entries(result)


if __name__ == "__main__":
    main()

"""Load SimplifyJobs new grad listings into the postings table.

Usage (from the repo root, with docker compose running and migrations applied):

    uv run skillscope-seed                       # downloads the latest listings, loads them
    uv run skillscope-seed --file data/listings.json --since 2026-09-01

Running it twice is safe: rows are matched on external_id and updated in place.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from collections.abc import Iterable, Iterator
from dataclasses import astuple, dataclass
from datetime import UTC, date, datetime
from pathlib import Path

import psycopg

from skillscope.config import database_url

LISTINGS_URL = (
    "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/"
    ".github/scripts/listings.json"
)
DEFAULT_FILE = Path(__file__).resolve().parents[3] / "data" / "listings.json"

UPSERT_SQL = """
INSERT INTO postings (external_id, source, company, title, category, locations, url,
                      sponsorship, active, posted_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (external_id) DO UPDATE SET
    source = EXCLUDED.source,
    company = EXCLUDED.company,
    title = EXCLUDED.title,
    category = EXCLUDED.category,
    locations = EXCLUDED.locations,
    url = EXCLUDED.url,
    sponsorship = EXCLUDED.sponsorship,
    active = EXCLUDED.active,
    posted_at = EXCLUDED.posted_at,
    updated_at = now()
"""


@dataclass(frozen=True)
class PostingRow:
    """One row for the postings table, in column order of UPSERT_SQL."""

    external_id: str
    source: str
    company: str
    title: str
    category: str | None
    locations: str | None
    url: str
    sponsorship: str | None
    active: bool
    posted_at: datetime


def to_row(listing: dict) -> PostingRow | None:
    """Map one SimplifyJobs listing to a PostingRow, or None if it should be skipped."""
    if not listing.get("is_visible", True):
        return None
    required = ("id", "company_name", "title", "url", "date_posted")
    if any(not listing.get(key) for key in required):
        return None

    locations = listing.get("locations") or []
    return PostingRow(
        external_id=f"simplify:{listing['id']}",
        source=listing.get("source") or "Simplify",
        company=listing["company_name"].strip(),
        title=listing["title"].strip(),
        category=listing.get("category"),
        locations=" | ".join(loc.strip() for loc in locations) or None,
        url=listing["url"],
        sponsorship=listing.get("sponsorship"),
        active=bool(listing.get("active", True)),
        posted_at=datetime.fromtimestamp(int(listing["date_posted"]), tz=UTC),
    )


def rows_from(listings: Iterable[dict], since: date | None = None) -> Iterator[PostingRow]:
    """Yield rows for listings worth keeping, optionally only those posted on/after `since`."""
    for listing in listings:
        row = to_row(listing)
        if row is None:
            continue
        if since is not None and row.posted_at.date() < since:
            continue
        yield row


def upsert_postings(conn: psycopg.Connection, rows: Iterable[PostingRow]) -> int:
    """Insert or update rows. Returns how many rows were sent."""
    batch = [astuple(row) for row in rows]
    with conn.cursor() as cur:
        cur.executemany(UPSERT_SQL, batch)
    conn.commit()
    return len(batch)


def load_listings(path: Path) -> list[dict]:
    if not path.exists():
        print(f"Downloading listings to {path} ...", file=sys.stderr)
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(LISTINGS_URL, path)
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="listings.json path")
    parser.add_argument(
        "--since", type=date.fromisoformat, help="only load postings on/after YYYY-MM-DD"
    )
    parser.add_argument(
        "--database-url",
        default=database_url(),
        help="Postgres URL (default: $DATABASE_URL or the docker-compose database)",
    )
    args = parser.parse_args(argv)

    listings = load_listings(args.file)
    with psycopg.connect(args.database_url) as conn:
        if conn.execute("SELECT to_regclass('postings')").fetchone()[0] is None:
            print(
                "The postings table doesn't exist yet. Create it with "
                "`uv run alembic upgrade head`, then rerun.",
                file=sys.stderr,
            )
            return 1
        count = upsert_postings(conn, rows_from(listings, since=args.since))
    print(f"Upserted {count} postings from {len(listings)} listings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

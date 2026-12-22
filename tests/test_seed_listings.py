from datetime import UTC, date, datetime

from skillscope.worker.seed_listings import rows_from, to_row

LISTING = {
    "id": "a12775f1",
    "source": "Simplify",
    "category": "Software",
    "company_name": " Anthropic ",
    "title": "Software Engineer, New Grad",
    "active": True,
    "date_posted": 1797616061,
    "url": "https://example.com/job",
    "locations": ["SF", "Seattle, WA"],
    "is_visible": True,
    "sponsorship": "Other",
}


def test_maps_listing_fields():
    row = to_row(LISTING)

    assert row is not None
    assert row.external_id == "simplify:a12775f1"
    assert row.company == "Anthropic"
    assert row.locations == "SF | Seattle, WA"
    assert row.posted_at == datetime.fromtimestamp(1797616061, tz=UTC)
    assert row.active is True


def test_skips_hidden_and_incomplete_listings():
    assert to_row({**LISTING, "is_visible": False}) is None
    assert to_row({**LISTING, "url": ""}) is None
    assert to_row({k: v for k, v in LISTING.items() if k != "title"}) is None


def test_empty_locations_become_null():
    assert to_row({**LISTING, "locations": []}).locations is None


def test_since_filter_keeps_only_recent_postings():
    old = {**LISTING, "id": "old", "date_posted": int(datetime(2026, 1, 1, tzinfo=UTC).timestamp())}
    rows = list(rows_from([LISTING, old], since=date(2026, 9, 1)))

    assert [r.external_id for r in rows] == ["simplify:a12775f1"]

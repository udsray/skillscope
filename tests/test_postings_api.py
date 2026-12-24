"""API tests: real HTTP requests against a real Postgres schema."""

from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from skillscope.api.main import create_app
from skillscope.models import Posting

NOW = datetime(2026, 12, 1, tzinfo=UTC)


def add_postings(engine: Engine, *postings: dict) -> list[int]:
    """Insert postings with sensible defaults; each dict overrides some fields."""
    rows = []
    for n, fields in enumerate(postings):
        values = {
            "external_id": f"test:{n}",
            "source": "Simplify",
            "company": "Acme",
            "title": "Software Engineer, New Grad",
            "category": "Software",
            "locations": "Seattle, WA | Remote",
            "url": f"https://example.com/{n}",
            "active": True,
            "posted_at": NOW - timedelta(days=n),
            **fields,
        }
        rows.append(Posting(**values))
    with Session(engine) as session:
        session.add_all(rows)
        session.commit()
        return [row.id for row in rows]


def test_lists_newest_first_with_page_info(client: TestClient, clean_db: Engine):
    add_postings(
        clean_db,
        {"title": "older", "posted_at": NOW - timedelta(days=5)},
        {"title": "newest", "posted_at": NOW},
        {"title": "middle", "posted_at": NOW - timedelta(days=2)},
    )

    body = client.get("/api/postings", params={"size": 2}).json()

    assert [p["title"] for p in body["items"]] == ["newest", "middle"]
    assert (body["total_items"], body["total_pages"], body["page"]) == (3, 2, 0)
    assert body["items"][0]["locations"] == ["Seattle, WA", "Remote"]


def test_filters_by_category_and_active(client: TestClient, clean_db: Engine):
    add_postings(
        clean_db,
        {"title": "keep"},
        {"title": "closed", "active": False},
        {"title": "data role", "category": "Data Science, AI & Machine Learning"},
    )

    body = client.get("/api/postings", params={"category": "Software", "active_only": True}).json()

    assert [p["title"] for p in body["items"]] == ["keep"]


def test_search_is_case_insensitive_on_title_or_company(client: TestClient, clean_db: Engine):
    add_postings(
        clean_db,
        {"title": "Backend Engineer"},
        {"company": "BackendCo", "title": "Engineer I"},
        {"title": "Frontend Engineer"},
    )

    body = client.get("/api/postings", params={"q": "BACKEND"}).json()

    assert {p["title"] for p in body["items"]} == {"Backend Engineer", "Engineer I"}


def test_search_treats_wildcards_as_text(client: TestClient, clean_db: Engine):
    add_postings(clean_db, {"title": "Engineer (100% remote)"}, {"title": "Engineer"})

    body = client.get("/api/postings", params={"q": "100%"}).json()

    assert [p["title"] for p in body["items"]] == ["Engineer (100% remote)"]


def test_posted_since_includes_the_whole_day(client: TestClient, clean_db: Engine):
    add_postings(
        clean_db,
        {"title": "minute before", "posted_at": datetime(2026, 11, 30, 23, 59, tzinfo=UTC)},
        {"title": "midnight", "posted_at": datetime(2026, 12, 1, tzinfo=UTC)},
        {"title": "next day", "posted_at": datetime(2026, 12, 2, tzinfo=UTC)},
    )

    body = client.get("/api/postings", params={"posted_since": "2026-12-01"}).json()

    assert [p["title"] for p in body["items"]] == ["next day", "midnight"]


def test_posted_since_is_utc_whatever_the_database_timezone(db_url: str, clean_db: Engine):
    add_postings(
        clean_db, {"title": "midnight UTC", "posted_at": datetime(2026, 12, 1, tzinfo=UTC)}
    )
    los_angeles_url = db_url + quote(" -ctimezone=America/Los_Angeles")

    with TestClient(create_app(los_angeles_url)) as client:
        on_the_day = client.get("/api/postings", params={"posted_since": "2026-12-01"}).json()
        day_after = client.get("/api/postings", params={"posted_since": "2026-12-02"}).json()

    assert (on_the_day["total_items"], day_after["total_items"]) == (1, 0)


def test_location_matches_any_listed_location_ignoring_case(client: TestClient, clean_db: Engine):
    add_postings(
        clean_db,
        {"title": "listed first", "locations": "Austin, TX | Remote"},
        {"title": "listed second", "locations": "NYC | Austin, TX"},
        {"title": "elsewhere", "locations": "NYC"},
        {"title": "no location", "locations": None},
    )

    body = client.get("/api/postings", params={"location": "aUSTin"}).json()

    assert {p["title"] for p in body["items"]} == {"listed first", "listed second"}


def test_location_treats_wildcards_as_text(client: TestClient, clean_db: Engine):
    add_postings(clean_db, {"title": "any", "locations": "NYC"})

    body = client.get("/api/postings", params={"location": "%"}).json()

    assert body["items"] == []


def test_new_filters_combine_and_count_every_match(client: TestClient, clean_db: Engine):
    recent, old = datetime(2026, 12, 5, tzinfo=UTC), datetime(2026, 11, 1, tzinfo=UTC)
    add_postings(
        clean_db,
        {"title": "match 1", "locations": "Austin, TX", "posted_at": recent},
        {"title": "match 2", "locations": "Austin, TX", "posted_at": recent},
        {"title": "too old", "locations": "Austin, TX", "posted_at": old},
        {"title": "wrong city", "locations": "NYC", "posted_at": recent},
    )

    params = {"posted_since": "2026-12-01", "location": "austin", "size": 1}
    body = client.get("/api/postings", params=params).json()

    assert (len(body["items"]), body["total_items"], body["total_pages"]) == (1, 2, 2)


def test_rejects_an_invalid_posted_since(client: TestClient):
    for value in ("not-a-date", "2026-02-30"):
        response = client.get("/api/postings", params={"posted_since": value})
        assert response.status_code == 422, value


def test_rejects_page_size_over_100(client: TestClient):
    assert client.get("/api/postings", params={"size": 500}).status_code == 422


def test_gets_one_posting_or_404(client: TestClient, clean_db: Engine):
    [posting_id] = add_postings(clean_db, {"title": "the one"})

    assert client.get(f"/api/postings/{posting_id}").json()["title"] == "the one"
    assert client.get("/api/postings/999999").status_code == 404


def test_health_checks_the_database(client: TestClient):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

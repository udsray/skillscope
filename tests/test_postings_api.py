"""API tests: real HTTP requests against a real Postgres schema."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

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

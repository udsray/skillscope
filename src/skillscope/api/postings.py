"""Read endpoints for job postings."""

from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import ColumnElement, func, or_, select

from skillscope.api.deps import SessionDep
from skillscope.api.schemas import Page, PostingOut
from skillscope.models import Posting

router = APIRouter(prefix="/api/postings", tags=["postings"])


def posting_filters(
    *,
    q: str | None = None,
    category: str | None = None,
    active_only: bool = False,
    posted_since: date | None = None,
    location: str | None = None,
) -> list[ColumnElement[bool]]:
    """WHERE conditions for a posting search. Each argument left empty adds no condition.

    Add a new filter here, as one more condition, and cover it in tests/test_postings_api.py.
    """
    conditions: list[ColumnElement[bool]] = []
    if q:
        # autoescape: a search for "100%" matches the text "100%", not everything.
        conditions.append(
            or_(
                Posting.title.icontains(q, autoescape=True),
                Posting.company.icontains(q, autoescape=True),
            )
        )
    if category:
        conditions.append(Posting.category == category)
    if active_only:
        conditions.append(Posting.active.is_(True))
    if posted_since:
        posted_since_dt = datetime.combine(posted_since, datetime.min.time(), tzinfo=timezone.utc)
        conditions.append(Posting.posted_at >= posted_since_dt)
    if location:
        conditions.append(Posting.locations.icontains(location, autoescape=True))
    return conditions


@router.get("", summary="Search postings, newest first")
def search_postings(
    session: SessionDep,
    q: Annotated[
        str | None, Query(max_length=100, description="Case-insensitive match on title or company")
    ] = None,
    category: Annotated[str | None, Query(description="Exact category, e.g. Software")] = None,
    active_only: Annotated[bool, Query(description="Only postings still open")] = False,
    posted_since: Annotated[
        date | None,
        Query(description="Posted on or after this date (UTC), e.g. 2026-12-01"),
    ] = None,
    location: Annotated[
        str | None,
        Query(
            max_length=100,
            description="Case-insensitive text match on locations, e.g. Seattle. Matches the text "
            "as stored: use NYC rather than New York, and WA also matches Milwaukee",
        ),
    ] = None,
    page: Annotated[int, Query(ge=0, description="Page number, from 0")] = 0,
    size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
) -> Page[PostingOut]:
    conditions = posting_filters(
        q=q,
        category=category,
        active_only=active_only,
        posted_since=posted_since,
        location=location,
    )
    total = session.scalar(select(func.count()).select_from(Posting).where(*conditions)) or 0
    rows = session.scalars(
        select(Posting)
        .where(*conditions)
        .order_by(Posting.posted_at.desc(), Posting.id.desc())
        .offset(page * size)
        .limit(size)
    ).all()
    return Page.of(rows, PostingOut.model_validate, page=page, size=size, total=total)


@router.get("/{posting_id}", summary="One posting by id")
def get_posting(posting_id: int, session: SessionDep) -> PostingOut:
    posting = session.get(Posting, posting_id)
    if posting is None:
        raise HTTPException(status_code=404, detail=f"Posting {posting_id} not found")
    return PostingOut.model_validate(posting)

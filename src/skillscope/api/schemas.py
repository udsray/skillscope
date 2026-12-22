"""Response shapes. Routes return these, never SQLAlchemy objects, so the API contract
doesn't change when the tables do."""

from collections.abc import Callable, Sequence
from datetime import datetime
from math import ceil
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, field_validator

T = TypeVar("T")
S = TypeVar("S")


class PostingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str
    source: str
    company: str
    title: str
    category: str | None
    locations: list[str]
    url: str
    sponsorship: str | None
    active: bool
    posted_at: datetime

    @field_validator("locations", mode="before")
    @classmethod
    def split_locations(cls, value: object) -> object:
        """The table stores locations " | "-joined; the API returns a list."""
        if value is None:
            return []
        if isinstance(value, str):
            return [part.strip() for part in value.split("|") if part.strip()]
        return value


class Page(BaseModel, Generic[T]):  # noqa: UP046 (Pydantic generics read clearer this way)
    items: list[T]
    page: int
    size: int
    total_items: int
    total_pages: int

    @classmethod
    def of(
        cls, rows: Sequence[S], mapper: Callable[[S], T], *, page: int, size: int, total: int
    ) -> "Page[T]":
        return cls(
            items=[mapper(row) for row in rows],
            page=page,
            size=size,
            total_items=total,
            total_pages=ceil(total / size) if size else 0,
        )

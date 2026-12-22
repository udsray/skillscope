"""SQLAlchemy models. They must match the Alembic migrations in migrations/versions/.

tests/test_migrations.py fails if the two drift apart, so change the schema by adding a
migration first, then update the model to match.
"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Identity, Index, Text, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Posting(Base):
    """One job posting, keyed by the source's own id so re-imports update instead of duplicating."""

    __tablename__ = "postings"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    external_id: Mapped[str] = mapped_column(Text, unique=True)
    source: Mapped[str] = mapped_column(Text)
    company: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(Text)
    # " | "-joined for now; normalize into a table if you need per-city queries.
    locations: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    sponsorship: Mapped[str | None] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(server_default=text("true"))
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


Index("idx_postings_posted_at", Posting.posted_at.desc())
Index("idx_postings_category", Posting.category)
Index("idx_postings_company_lower", func.lower(Posting.company))

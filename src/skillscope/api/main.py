"""The SkillScope API.

Run it locally (with docker compose up and migrations applied):

    uv run uvicorn skillscope.api.main:app --reload

Swagger UI is at http://localhost:8000/docs.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from skillscope.api import postings
from skillscope.api.deps import SessionDep
from skillscope.config import sqlalchemy_url


def create_app(database_url: str | None = None) -> FastAPI:
    """Build the app. Tests pass their own database URL; the server uses $DATABASE_URL."""
    engine = create_engine(sqlalchemy_url(database_url), pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    app = FastAPI(
        title="SkillScope API",
        version="0.1.0",
        description="New grad software job postings and the skills they ask for.",
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.include_router(postings.router)

    @app.get("/health", tags=["ops"], summary="Health check, including the database")
    def health(session: SessionDep) -> dict[str, str]:
        try:
            session.execute(text("SELECT 1"))
        except OperationalError as exc:
            raise HTTPException(status_code=503, detail="database unavailable") from exc
        return {"status": "ok"}

    return app


app = create_app()

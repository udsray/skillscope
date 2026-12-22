# SkillScope

A job-market intelligence service: it collects new grad software postings, extracts the skills
they ask for with an LLM, and answers questions about the market with citations. This is a
portfolio project. Correct, tested, readable code matters more than speed.

## Layout

One Python project (3.12+, managed with uv):

- `src/skillscope/api/`: FastAPI app. `main.py` builds it, `postings.py` holds the routes and
  the `posting_filters` pattern, `schemas.py` the Pydantic response models.
- `src/skillscope/models.py`: SQLAlchemy 2 models. `config.py`: settings from the environment.
- `src/skillscope/worker/`: background jobs. The seed loader now; from Dec 26 a Postgres job
  queue with parallel workers and LLM skill extraction.
- `migrations/`: Alembic migrations. `tests/`: pytest, against a real Postgres.
- `web/`: React and TypeScript dashboard (after Jan 15, not started).
- `docs/`: the Claude Code learning track and the AI-use log.
- `docker-compose.yml`: Postgres 17 with pgvector on localhost:5432 (user, password and
  database are all `skillscope`).

## Commands

- Start the database: `docker compose up -d`
- Apply migrations: `uv run alembic upgrade head`
- Run the API: `uv run uvicorn skillscope.api.main:app --reload` (Swagger UI at
  http://localhost:8000/docs)
- Load data: `uv run skillscope-seed`
- Test: `uv run pytest` (database tests need `docker compose up -d`; they skip without it)
- Lint and format: `uv run ruff check . && uv run ruff format .`

## Rules

- Change the schema only by adding a migration:
  `uv run alembic revision -m "<what>" --rev-id <next number, 4 digits>`, then write
  `upgrade()` and `downgrade()` by hand. Never edit an existing migration (a hook blocks it).
  Update `models.py` to match; `tests/test_migrations.py` fails if they drift.
- Every behavior change ships with a test. API: tests through `TestClient` against the real
  test schema, following `tests/test_postings_api.py`. Pure functions: plain unit tests.
- Routes return Pydantic models from `schemas.py`, never SQLAlchemy objects. Paged endpoints
  return `Page`.
- Validate query parameters with `Query(...)` constraints, as `search_postings` does.
- Build SQL with SQLAlchemy expressions or bound parameters, never by formatting strings.
- Type hints everywhere, small pure functions, ruff clean, no global state beyond the app's
  engine.
- Workers run in parallel and can crash at any point. Every write a job makes must be an
  idempotent upsert, and only the worker that holds a job's lease may mark it done.
- Config comes from environment variables. Never read or write `.env` files, never commit
  secrets or API keys.
- Before saying a task is done, run the relevant tests and show the command and the result.
- Don't push to GitHub. I push myself.

## Git

- One feature per branch: `feat/<short-name>`, `fix/<short-name>`.
- Conventional Commit messages: `feat(api): add posted-since filter`.

## How to work with me

I'm using this project to learn, and I'll be asked about it in interviews.
- For anything bigger than a small fix, propose a plan first and wait for my go-ahead.
- Name the trade-offs when there's more than one reasonable design.
- Keep changes small enough that I can read the whole diff.
- When you're unsure about a requirement, ask rather than guess.

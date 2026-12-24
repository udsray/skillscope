# SkillScope

A job-market intelligence service for new grad software roles. It collects public job postings,
extracts the skills they ask for with an LLM, and answers questions about the market with
citations to real postings.

Built as a portfolio project with [Claude Code](https://code.claude.com/docs/en/overview).
How I used AI and what I reviewed myself is logged in [docs/ai-workflow.md](docs/ai-workflow.md).

## Architecture

| Part | Stack | Status |
| --- | --- | --- |
| API | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic | Postings search and detail endpoints |
| Database | PostgreSQL 17 with pgvector, Alembic migrations | `postings` table; the job queue from Dec 26 |
| Workers | Python, psycopg | Seed loader; job queue and LLM extraction by Dec 31 |
| Q&A, agent and MCP server | Python, in the same FastAPI app | Jan 6 to 10 |
| Deploy | AWS EC2 (Docker Compose, Caddy), RDS Postgres | Jan 11 to 13 |
| `web/` | React, TypeScript | After Jan 15 |

Ingestion runs in the background. Workers claim jobs from a queue table in Postgres with
`SELECT ... FOR UPDATE SKIP LOCKED`, fetch posting text, extract skills with an LLM, and write
results with idempotent upserts, so any worker can crash and another picks up its job. The API
reads from Postgres.

## Run it locally

Needs Docker and [uv](https://docs.astral.sh/uv/).

```bash
docker compose up -d                       # Postgres on localhost:5432
uv sync                                    # Python and dependencies into .venv
uv run alembic upgrade head                # create the tables
uv run skillscope-seed                     # load about 18,000 postings
uv run uvicorn skillscope.api.main:app --reload   # API on :8000, Swagger UI at /docs
curl "http://localhost:8000/api/postings?q=backend&category=Software&active_only=true"
```

## Test

```bash
uv run pytest                              # API, migrations and seed tests on a real Postgres
uv run ruff check . && uv run ruff format --check .
```

Tests create a throwaway schema, apply the migrations, and drop it afterwards. CI runs lint and
tests on every push and pull request (`.github/workflows/ci.yml`).

## API

| Method and path | What it does |
| --- | --- |
| `GET /api/postings` | Search, newest first. Params: `q`, `category`, `active_only`, `posted_since` (UTC date), `location`, `page`, `size` (max 100) |
| `GET /api/postings/{id}` | One posting, 404 if missing |
| `GET /health` | Health check, including the database |

## Working on this repo with Claude Code

- `CLAUDE.md`: project rules and commands Claude reads in every session
- `.claude/settings.json`: what Claude may run without asking, and what it may never run
- `.claude/hooks/protect_files.py`: blocks edits to `.env`, `.git/` and existing migrations
- `.claude/agents/code-reviewer.md`: a review subagent
- `.claude/skills/preflight/`: `/preflight` runs tests and review before a commit
- `docs/claude-code-track.md`: the build schedule (v0.1 Dec 31, v1 Jan 15) and the Claude Code
  learning plan

## Data

Postings come from the public
[SimplifyJobs New-Grad-Positions](https://github.com/SimplifyJobs/New-Grad-Positions) tracker.

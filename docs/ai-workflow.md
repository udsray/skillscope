# How I used AI on this project


## Delegated to Claude Code

- 2026-12-21: starter scaffold (FastAPI API, Alembic migrations, seed loader, tests, CI, Claude Code config)
- 2026-12-24: fixed the file protection hook, which failed silently on Windows because it called `python3`. It now runs through uv.
- 2026-12-24: failing tests and API parameters for the `posted_since` and `location` filters. I wrote the filter conditions that make the tests pass.

## Decided or written myself, and why

- 2026-12-21: Using only Python across the project as it is the language I am most comfortablw with, and the LLM tooling is Python-first.
- 2026-12-24: added two more filter conditions (location and posted since) to the postings endpoint. Also set the posted_since timestamp to midnight in UTC as the user sends only the date and not the specific timestamp. Postgres could otherwise use the session time zone which might cause problems. 

## Caught in review

Bugs, wrong assumptions or weak tests that Claude produced and I found:

-

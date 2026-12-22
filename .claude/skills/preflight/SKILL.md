---
name: preflight
description: Pre-commit check for SkillScope. Runs the tests for the parts that changed, gets a review from the code-reviewer subagent, and drafts a commit message.
disable-model-invocation: true
---

Run a preflight check on my uncommitted changes. Extra focus, if any: $ARGUMENTS

1. Run `git status --short` to see which areas changed: Python (`src/`, `tests/`,
   `migrations/`), `web/`, other.
2. Run the checks for each changed area:
   - Python: `uv run ruff check . && uv run ruff format --check . && uv run pytest -q`
     (needs `docker compose up -d`; if the database tests are skipped, say so)
   - `web/` (once it exists): the lint and test scripts in `web/package.json`
3. If a check fails, stop. Show the failing output and your diagnosis. Don't fix anything unless
   I ask.
4. Ask the code-reviewer subagent to review the diff.
5. Reply with three short sections:
   - **Checks**: each command you ran and whether it passed
   - **Review**: only the findings that should block the commit
   - **Commit message**: one Conventional Commit message for the change

Don't commit. I decide when to commit.

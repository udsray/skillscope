# Learning Claude Code while building SkillScope

This guide pairs each phase of the SkillScope plan with the Claude Code features worth learning
in that phase. Each step gives you a goal, the feature it teaches, and a prompt to paste. Change
the prompts freely: they are starting points, not scripts.

The rule that runs through all of it is the one employers wrote into their postings: use AI to
move fast, and own every line. Read every diff. Ask "why" until you could defend the code in an
interview without Claude in the room.

## The schedule

| Dates | What you build | What you learn in Claude Code |
| --- | --- | --- |
| Dec 21 | Day 0 and session 1: tools installed, tests green | CLAUDE.md, permission modes, plan mode |
| Dec 21 to 23 | API filters and stats; repo on GitHub with CI green | Learning style, `/plan`, tests first, `/rewind`, `/preflight` |
| Dec 26 to 31 | Job queue, parallel workers, LLM extraction. **v0.1 on Dec 31** | Subagents, writing a skill, writing a hook |
| Jan 2 to 5 | Evals, crash test, benchmark | Evals as the definition of done, headless mode |
| Jan 6 to 10 | Q&A with citations, agent, MCP server | MCP from both sides, `/code-review`, `/security-review` |
| Jan 11 to 13 | Deploy on AWS | Keeping irreversible actions for yourself |
| Jan 14 to 15 | README, demo video, resume v2. **v1 on Jan 15** | Drafting with Claude, rewriting in your own words |

This assumes about 5 focused hours a day, with Dec 24, Dec 25 and Jan 1 off. If you fall
behind, drop the MCP server first, then the Q&A endpoint. Keep the evals, the crash test and the
deploy: they back your strongest resume bullets.

## Day 0 (Dec 21): setup, about an hour

### Install the tools

| Tool | Why | Install |
| --- | --- | --- |
| Claude Code | The agent you'll build with | macOS, Linux, WSL: `curl -fsSL https://claude.ai/install.sh \| bash`. Windows PowerShell: `irm https://claude.ai/install.ps1 \| iex`. Then `claude --version` |
| Docker Desktop | Postgres locally (and for the tests) | docker.com |
| uv | Python itself and every dependency | `curl -LsSf https://astral.sh/uv/install.sh \| sh` (see docs.astral.sh/uv) |
| Git, GitHub CLI | Version control, pushing, CI | `gh` from cli.github.com |

Claude Code needs a Claude Pro, Max, Ultra, Team or Enterprise plan, or a Console account.
On native Windows, install Git for Windows too. The project's hook runs `python3`, so make sure
that command works in your shell (uv can install Python: `uv python install 3.12`).

From Dec 26 you also need an API key for the LLM calls in the workers, for example from the
Claude Console. That is separate from your Claude Code plan. It goes in `.env` (copied from
`.env.example`), never in the repo, and you load it with `uv run --env-file .env <command>`.
A few dollars covers this whole project if you use a small model.

### Get the starter running

```bash
cd skillscope
git init && git add . && git commit -m "chore: starter scaffold"
docker compose up -d                       # Postgres
uv sync                                    # installs Python 3.12+ if needed, plus dependencies
uv run alembic upgrade head                # creates the postings table
uv run skillscope-seed                     # downloads and loads about 18,000 postings
uv run pytest                              # 14 tests, all against Postgres
uv run uvicorn skillscope.api.main:app --reload
# new terminal:
curl "http://localhost:8000/api/postings?q=backend&category=Software&size=3"
```

Open http://localhost:8000/docs to see the API in Swagger UI.

All of this was run end to end before you got it: migrations, seed (twice, to check it doesn't
duplicate rows), the 14 tests, and live calls to every endpoint.

### Start Claude Code

From the repo root, run `claude` and log in when prompted. Then type `/` to browse the commands
and skills, including the project's own `/preflight`.

## Session 1 (Dec 21): get oriented

**You learn:** how Claude reads `CLAUDE.md`, permission modes, plan mode, `/context`, `/diff`.

1. Press `Shift+Tab` a few times and watch the mode label change. Plan mode reads and plans
   but doesn't edit. Manual mode asks before each edit or command.
2. In plan mode, ask:

   ```text
   Read CLAUDE.md and explore the repo. Walk me through what happens when someone calls
   GET /api/postings?q=backend&category=Software, from the FastAPI route to the SQL that
   SQLAlchemy sends to Postgres. Then tell me which parts of the code you'd change first to add
   a "posted since" filter. Don't change anything.
   ```

3. Run `/context` to see what's taking up Claude's context: CLAUDE.md, the files it read, the
   conversation.
4. Switch to Manual mode and ask about the tests, the part of the starter you'll copy most:

   ```text
   Run uv run pytest. Then explain tests/conftest.py: how each test session gets its own
   schema, how the migrations are applied to it, and why tests/test_migrations.py exists.
   ```

5. Make one small change yourself with Claude (for example, add a `source` filter), then run
   `/diff` to read every change. Commit it yourself, or ask Claude to commit on a branch.

Open `.claude/settings.json` and read the `permissions` block. Claude can run `uv run` and
read-only git commands without asking. It is blocked from reading `.env`, from pushing, and from
`alembic downgrade`, which drops tables. Deny rules win over allow rules: `uv run *` is allowed,
but `uv run alembic downgrade *` is still blocked.

## Dec 21 to 23: the API, on GitHub with CI green

**You learn:** the Learning output style, `/plan`, test-first prompting, `/rewind`,
`/preflight`, fixing CI from a log.

1. **Push and get CI green.** Create the repo and push it yourself:
   `gh repo create skillscope --private --source . --push`. The workflow in
   `.github/workflows/ci.yml` runs lint and the tests on every push and pull request.
   If a job fails:

   ```text
   CI failed. Here is the failing log: <paste>. Explain the root cause, then fix it.
   ```

2. **Turn on the Learning style** for build sessions: `/output-style learning`. Claude handles
   the routine parts and leaves `TODO(human)` markers where there's a real design decision, then
   waits for you to write those lines. Switch back with `/output-style default` when you just
   need something done.

   Do one task per session and run `/clear` between tasks so each starts with a clean context.

3. **Task A: filters.** Start with `/plan`:

   ```text
   /plan Add two filters to GET /api/postings: posted_since (ISO date) and location
   (case-insensitive substring of the locations column). Follow the posting_filters pattern.
   Tests first: add failing cases to tests/test_postings_api.py, then make them pass.
   ```

   Read the plan, push back on anything you don't like, then approve it.

4. **Task B: stats endpoints.**

   ```text
   Add a stats router with GET /api/stats/top-companies?limit=10 (company, posting count) and
   GET /api/stats/weekly?weeks=12 (week start, posting count, by category). Use a SQLAlchemy
   GROUP BY query, not counting in Python. Show me the SQL you expect Postgres to run and
   explain which index helps it. Tests with inserted rows, like the postings tests.
   ```

5. **When a change goes wrong,** don't argue with it: run `/rewind` to roll the conversation and
   code back to an earlier point, then ask differently.

6. **Before every commit,** run `/preflight`. It's a skill in `.claude/skills/preflight/`: it
   runs the right tests, asks the `code-reviewer` subagent to review the diff, and drafts a
   commit message. Open both files and read them. They're plain Markdown.

7. **See a hook at work.** `.claude/hooks/protect_files.py` runs before every Edit or Write and
   blocks changes to `.env`, `.git/` and existing migrations. Ask Claude to edit
   `migrations/versions/0001_create_postings.py` and watch the hook stop it. That's the
   difference between a rule in CLAUDE.md (a request) and a hook (enforced). Run `/hooks` to
   see what's registered.

If you have time left: give every parameter and response in the stats router a description and
an example, so `/docs` reads like real documentation.

## Dec 26 to 31: job queue and LLM extraction, then v0.1

This is the distributed-systems part of the project. Several worker processes pull jobs from one
queue at the same time, any of them can crash mid-job, and nothing may be lost or saved twice.
The queue is a table in Postgres, so there is no extra service to run or pay for.

**You learn:** research in a subagent, writing your own skill and hook, a long plan with
checkpoints.

1. **Write your first skill, `/new-migration`.** You need two migrations this week (the job
   queue and the extraction results), so automate the routine:

   ```text
   Create a project skill at .claude/skills/new-migration/SKILL.md that I invoke as
   /new-migration <description>. It finds the next 4-digit revision id, runs
   uv run alembic revision -m "<description>" --rev-id <id>, writes upgrade() and downgrade(),
   updates models.py to match, applies it with uv run alembic upgrade head, and runs
   uv run pytest (test_migrations.py catches a model that doesn't match). Set
   disable-model-invocation: true because it changes files.
   ```

2. **Research in a subagent** so the details don't flood your main session:

   ```text
   Use a subagent to find out how Greenhouse, Lever and Ashby expose public job postings as
   JSON. Report only: URL patterns, the field that holds the description, and rate limit
   guidance. No code yet.
   ```

3. **Design the queue in plan mode.** Learning style on, so you write the core SQL yourself:

   ```text
   /plan Design a job queue in Postgres for the worker.
   - A jobs table (new migration): kind (fetch or extract), posting_id, status (queued, running,
     done, dead), attempts, run_after, locked_until, last_error. One job per kind and posting.
   - Workers claim one job at a time with SELECT ... FOR UPDATE SKIP LOCKED, set a lease
     (locked_until), and can reclaim a running job whose lease has expired.
   - On failure: retry with exponential backoff via run_after; after 5 attempts, mark it dead
     and keep last_error.
   - A job is marked done only by the worker that still holds its lease.
   - Every write the job makes is an idempotent upsert keyed by posting.
   Leave the claim query and the mark-done update to me as TODO(human). Explain how two workers
   could still run the same job, and why the design stays correct when they do.
   ```

   Make sure you can explain these in an interview:
   - **SKIP LOCKED:** a worker skips rows another transaction has locked instead of waiting,
     so two workers never claim the same job at once.
   - **Leases:** a worker that crashes stops holding its job; once `locked_until` passes,
     another worker claims it. Nothing gets stuck.
   - **At-least-once:** a slow worker can lose its lease while still running, so a job can run
     twice. That's why every write is an upsert and only the lease holder marks it done.
   - **Dead letters:** a posting that always fails stops after 5 attempts instead of looping.

4. **Fetch and extract.** In Learning style, write the Pydantic schema yourself: it's the part
   interviewers ask about.

   ```text
   Implement the two job kinds. fetch: download the description for postings whose URL is a
   Greenhouse, Lever or Ashby board, about one request a second per host. extract: call the LLM
   with the description and return JSON matching my Pydantic schema (skill, and whether it is
   required, preferred or only mentioned in the duties), then upsert the results. Read the API
   key from ANTHROPIC_API_KEY. Log tokens used and cost per job. Unit tests with a fake LLM.
   ```

   Start with about 500 postings. Your extraction now repeats, automatically, the tagging behind
   the skills report you read.

5. **Run workers in parallel.**

   ```text
   Add a Dockerfile for the project (uv, Python 3.12) and a worker service to
   docker-compose.yml that runs the worker loop, so that `docker compose up -d --scale worker=4`
   runs four workers against the same database.
   ```

6. **Write your first hook.**

   ```text
   Add a PostToolUse hook that runs `uv run ruff format` on any .py file Claude edits. Put the
   script in .claude/hooks/ and register it in .claude/settings.json. Explain how the hook gets
   the file path and what happens if it fails.
   ```

7. **Ship v0.1 on Dec 31.** Add `GET /api/skills/top?category=&limit=` to the API, update the
   README, run `/preflight`, then tag and push it yourself: `git tag v0.1 && git push --tags`.

## Jan 2 to 5: evals, crash test, benchmark

**You learn:** evals as the definition of done, headless mode.

1. **Label 50 postings by hand** into `data/labels/`. Have Claude build a small labeling CLI;
   you do the labeling.

2. **Build the eval and put it in CI.** Write the F1 calculation yourself (Learning style).

   ```text
   Build an eval script: run extraction on the 50 labeled postings, report precision, recall
   and F1 per skill and overall, and exit non-zero if overall F1 drops below a threshold in
   eval.toml. Add a CI job that runs it only when src/skillscope/worker/ changes, with the API
   key from a GitHub Actions secret.
   ```

   Add the secret yourself in the repo settings on GitHub.

3. **Crash test.**

   ```text
   Write a crash test script: enqueue 200 jobs with a fake LLM that takes 2 seconds, start 4
   workers, kill one with SIGKILL partway through, wait for the queue to drain, then check that
   every job is done and every posting has exactly one result set. Print the numbers. Explain
   what would break if the writes were not idempotent.
   ```

4. **Benchmark.** With the fake LLM, measure jobs per minute with 1, 2 and 4 workers. Put the
   table in the README with one sentence on why throughput stops growing (database round trips,
   LLM rate limits, or CPU). Numbers like these make the resume bullets.

5. **Headless mode.** `claude -p "<prompt>"` runs once and prints the answer, which makes Claude
   scriptable. Try it on eval failures:

   ```bash
   claude -p "Read data/eval/failures.json and group the extraction mistakes into patterns. \
   Suggest one prompt change per pattern."
   ```

## Jan 6 to 10: Q&A, agent, MCP server

**You learn:** MCP from both sides (building a server, then using it in Claude Code),
`/code-review` and `/security-review`.

1. **Embeddings.** Ask in plan mode for the trade-offs between a small local embedding model and
   an embeddings API (cost, speed, memory on a small server), pick one, and store vectors in
   pgvector with `/new-migration`.
2. **Q&A with citations** as a new router in the same FastAPI app: answer from retrieved
   postings, cite them, and decline when the evidence is missing.
3. **Agent with two tools:** SQL stats over postings and vector search.
4. **MCP server** in `src/skillscope/mcp/` with the official MCP Python SDK, exposing the same
   two tools, run by a `skillscope-mcp` script. From the repo root, connect it to Claude Code:

   ```bash
   claude mcp add --transport stdio skillscope -- uv run --directory "$(pwd)" skillscope-mcp
   ```

   In a session, run `/mcp` to check it's connected, then ask: "Using the skillscope tools,
   which skills grew fastest in Seattle postings this month?" You are now testing your own
   product with an AI client, which is a strong interview story.
5. **Review before merging.** `/code-review` checks the diff for bugs. `/security-review` looks
   for issues like injection: job text and LLM output are untrusted input, so add
   prompt-injection cases to the eval suite on purpose.

## Jan 11 to 13: deploy on AWS

**You learn:** keeping humans in charge of irreversible actions.

Before you start, add these to the `deny` list in `.claude/settings.json`, so only you touch real
infrastructure: `"Bash(aws *)"`, `"Bash(ssh *)"`. Claude writes the files and the runbook; you
run the commands. `alembic downgrade` is already denied, so Claude can't drop tables either.

1. **Set an AWS budget alarm first.** You do this in the AWS console.
2. **Plan the setup:**

   ```text
   /plan Deploy SkillScope cheaply: one small EC2 instance running Docker Compose (the API,
   2 workers, Caddy for HTTPS on my domain) and RDS Postgres with the pgvector extension,
   reachable only from the instance. Secrets in an env file on the server and in GitHub Actions
   secrets, never in the repo. On every merge to main, GitHub Actions connects over SSH, runs
   the migrations, then docker compose up. Write a production compose file, the workflow, and
   docs/deploy.md with the exact console steps and commands for me to run. Estimate the
   monthly cost.
   ```

3. **Logs you can show.** Structured JSON logs with latency and LLM cost per request, and a
   README section with the numbers from a day of traffic.

Caddy needs a domain that points at the instance; one costs a few dollars a year.

## Jan 14 to 15: write-up, then v1

Ask Claude to draft the README from the code and docs, then rewrite it in your own words. It
should read like a design doc: architecture, trade-offs, eval scores, crash-test and benchmark
numbers, costs. Record a two-minute demo video, update your resume bullets with the measured
numbers, and pin the repo.

Keep `docs/ai-workflow.md` up to date throughout the project, in three short lists:

- what you delegated to Claude
- what you decided or wrote yourself, and why
- bugs or bad suggestions you caught in review

That file answers the question postings keep asking: can you use AI tools and still own the
code?

## After Jan 15, if you want more

- **Dashboard** in `web/` (React, TypeScript, Vite): skill trends, resume-to-posting match, chat.
  Ask for typed API client code generated from the OpenAPI spec at `/openapi.json`, not
  hand-written types. This adds the TypeScript and React that 46% and 39% of postings name.
- **Terraform** for the AWS setup. Add `"Bash(terraform apply *)"` to the deny list first:
  Claude can write the Terraform and run `terraform plan`; you read the plan and apply.
- **Tracing** with OpenTelemetry across the API, agent and workers.

## Habits that make a difference

- One task per session. `/clear` between tasks; `/compact` when a long task fills the context.
- Plan first for anything bigger than a small fix.
- Tests first. A failing test is the clearest prompt you can write.
- Read every diff (`/diff`) before you accept or commit.
- When Claude gets a convention wrong twice, add it to CLAUDE.md (`/memory` opens it).
- Commit often, so a bad turn costs minutes. `/rewind` undoes within a session.
- Watch your plan limits with `/usage`.

## Reference

- Claude Code docs: https://code.claude.com/docs/en/overview
- Extension features compared (CLAUDE.md, skills, subagents, hooks, MCP):
  https://code.claude.com/docs/en/features-overview
- Output styles, including Learning: https://code.claude.com/docs/en/output-styles
- Skills: https://code.claude.com/docs/en/skills
- Subagents: https://code.claude.com/docs/en/sub-agents
- Hooks: https://code.claude.com/docs/en/hooks-guide
- Permissions: https://code.claude.com/docs/en/permissions
- MCP: https://code.claude.com/docs/en/mcp
- GitHub Actions: https://code.claude.com/docs/en/github-actions
- Postgres `SKIP LOCKED`: https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE
- FastAPI tutorial: https://fastapi.tiangolo.com/tutorial/
- SQLAlchemy 2 tutorial: https://docs.sqlalchemy.org/en/20/tutorial/
- Alembic tutorial: https://alembic.sqlalchemy.org/en/latest/tutorial.html
- Free course: Claude Code 101 on https://academy.claude.com

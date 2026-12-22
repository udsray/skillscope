#!/usr/bin/env python3
"""PreToolUse hook: stop Claude's Edit and Write tools from touching files that must not change.

Claude Code sends the pending tool call as JSON on stdin. Exiting with code 2 blocks the call,
and whatever we print to stderr is shown to Claude so it can change course.

Blocked:
- .env files (secrets). .env.example is allowed.
- anything inside .git/
- existing Alembic migrations. Applied migrations are history: change the schema with a new file.
"""

import json
import re
import sys
from pathlib import Path

MIGRATION = re.compile(r"(^|/)migrations/versions/[^/]+\.py$")


def reason_to_block(file_path: str) -> str | None:
    path = file_path.replace("\\", "/")
    name = path.rsplit("/", 1)[-1]

    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return f"{file_path} holds secrets. Ask the user to edit it themselves."
    if "/.git/" in f"/{path}":
        return f"{file_path} is inside .git/. Use git commands instead."
    if MIGRATION.search(path) and Path(file_path).exists():
        return (
            f"{file_path} is an existing Alembic migration and must not change. "
            "Add a new migration with the next revision number instead."
        )
    return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("protect_files hook: can't read the tool call, blocking to be safe.", file=sys.stderr)
        return 2

    file_path = (event.get("tool_input") or {}).get("file_path") or ""
    reason = reason_to_block(file_path) if file_path else None
    if reason:
        print(f"Blocked by .claude/hooks/protect_files.py: {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Claude Code Stop hook: repo-wide checks before the agent finishes.

Catches what the per-edit hook cannot see, such as files created by shell commands.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def main() -> int:
    # Block at most once per turn, otherwise an unfixable failure loops forever.
    if json.load(sys.stdin).get("stop_hook_active"):
        return 0
    failures = []
    for command in (["check_architecture.py"], ["module_map.py", "--check"]):
        result = subprocess.run(
            [sys.executable, str(TOOLS / command[0]), *command[1:]], capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            failures.append(result.stdout + result.stderr)
    print(*failures, sep="\n", file=sys.stderr)
    return 2 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Claude Code PostToolUse hook: lint the edited file and report back to the agent.

Exit code 2 makes Claude Code show stderr to the agent so it fixes the problem.
A linter that is not installed is skipped.
"""

from __future__ import annotations

import configparser
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def type_check(path: Path) -> list[tuple[list[str], Path]]:
    """Run mypy when `path` is inside a directory that mypy.ini has adopted."""
    mypy = ROOT / "tools" / ".venv" / "bin" / "mypy"
    config = configparser.ConfigParser()
    config.read(ROOT / "mypy.ini")
    adopted = [ROOT / entry.strip() for entry in config.get("mypy", "files", fallback="").split(",") if entry.strip()]
    if not mypy.exists() or not any(path.is_relative_to(directory) for directory in adopted):
        return []
    return [([str(mypy)], ROOT)]


def commands_for(path: Path) -> list[tuple[list[str], Path]]:
    architecture = ([sys.executable, str(ROOT / "tools" / "check_architecture.py"), str(path)], ROOT)
    if path.suffix == ".py":
        ruff = shutil.which("ruff")
        lint = [([ruff, "check", "--no-cache", str(path)], ROOT)] if ruff else []
        return [architecture, *lint, *type_check(path)]
    lens = ROOT / "lens"
    binaries = lens / "node_modules" / ".bin"
    if path.suffix not in {".ts", ".tsx"} or not path.is_relative_to(lens) or not binaries.exists():
        return [architecture]
    return [
        architecture,
        ([str(binaries / "oxlint"), str(path)], lens),
        ([str(binaries / "prettier"), "--check", str(path)], lens),
        ([str(binaries / "depcruise"), "src"], lens),
        ([str(binaries / "tsc"), "-p", "tsconfig.app.json", "--noEmit"], lens),
    ]


def main() -> int:
    file_path = json.load(sys.stdin).get("tool_input", {}).get("file_path")
    if not file_path:
        return 0
    path = Path(file_path).resolve()
    # Markdown is included so context budgets are enforced as docs are edited.
    skipped = path.suffix not in {".py", ".ts", ".tsx", ".md"} or "fixtures" in path.parts
    if skipped or not path.is_file() or not path.is_relative_to(ROOT):
        return 0
    failures = []
    for command, cwd in commands_for(path):
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            failures.append(result.stdout + result.stderr)
    print(*failures, sep="\n", file=sys.stderr)
    return 2 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

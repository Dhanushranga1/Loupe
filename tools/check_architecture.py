#!/usr/bin/env python3
"""Enforce file size, function size, file placement and naming, import boundaries and context budgets.

Violations that predate these rules are listed in architecture_baseline.json.
A check fails only on a violation that is new or has grown, so the baseline
can shrink but never silently expand.

    check_architecture.py [paths...]     check the whole repo, or just `paths`
    check_architecture.py --update-baseline
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

from boundaries import forbidden_imports
from context_budget import oversized_context
from layout import is_allowed_location

ROOT = Path(__file__).resolve().parent.parent
BASELINE_PATH = ROOT / "tools" / "architecture_baseline.json"
MAX_FILE_LINES = 300
MAX_FUNCTION_LINES = 40
CHECKED_SUFFIXES = {".py", ".ts", ".tsx"}
CATCH_ALL_STEMS = {"utils", "helpers", "misc", "common"}


def source_files() -> list[str]:
    command = ["git", "ls-files", "--cached", "--others", "--exclude-standard"]
    listed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True)
    return [
        path
        for path in listed.stdout.splitlines()
        if Path(path).suffix in CHECKED_SUFFIXES and "/fixtures/" not in path and (ROOT / path).is_file()
    ]


def long_functions(tree: ast.AST, prefix: str = "") -> dict[str, int]:
    found: dict[str, int] = {}
    for node in ast.iter_child_nodes(tree):
        name = prefix
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = f"{prefix}{node.name}."
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNCTION_LINES:
                found[name.rstrip(".")] = length
        found.update(long_functions(node, name))
    return found


def violations_in(path: str) -> dict[str, int]:
    """Map a stable violation key to its size (1 for yes/no violations)."""
    text = (ROOT / path).read_text(encoding="utf-8")
    found: dict[str, int] = {}
    line_count = len(text.splitlines())
    if line_count > MAX_FILE_LINES:
        found[f"file-too-long {path}"] = line_count
    if not is_allowed_location(path):
        found[f"misplaced-file {path}"] = 1
    if Path(path).stem in CATCH_ALL_STEMS and "tests/" not in path:
        found[f"catch-all-name {path}"] = 1
    if path.endswith(".py"):
        tree = ast.parse(text, filename=path)
        for name, length in long_functions(tree).items():
            found[f"function-too-long {path}::{name}"] = length
        for target in forbidden_imports(path, tree):
            found[f"forbidden-import {path} -> {target}"] = 1
    return found


def collect(paths: list[str]) -> dict[str, int]:
    found: dict[str, int] = {}
    for path in paths:
        found.update(violations_in(path))
    return found


def new_or_grown(current: dict[str, int], baseline: dict[str, int]) -> dict[str, int]:
    return {key: size for key, size in current.items() if size > baseline.get(key, 0)}


def update_baseline(baseline: dict[str, int] | None) -> int:
    """Create the baseline once; afterwards only allow it to shrink."""
    current = collect(source_files())
    if baseline is not None:
        added = new_or_grown(current, baseline)
        if added:
            print("Refusing to grow the baseline. Fix these first:", *sorted(added), sep="\n  ")
            return 1
    BASELINE_PATH.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
    print(f"Baseline written: {len(current)} known violations.")
    return 0


def requested_files(arguments: list[str]) -> list[str]:
    tracked = source_files()
    if not arguments:
        return tracked
    wanted = {Path(argument).resolve() for argument in arguments}
    return [path for path in tracked if (ROOT / path).resolve() in wanted]


def main(arguments: list[str]) -> int:
    baseline = json.loads(BASELINE_PATH.read_text()) if BASELINE_PATH.exists() else None
    if arguments == ["--update-baseline"]:
        return update_baseline(baseline)
    found = collect(requested_files(arguments)) | oversized_context(ROOT)
    failures = new_or_grown(found, baseline or {})
    for key, size in sorted(failures.items()):
        print(f"{key} (now {size}, allowed {(baseline or {}).get(key, 'none')})", file=sys.stderr)
    if failures:
        print("See CLAUDE.md for the rules. Do not edit the baseline to pass.", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

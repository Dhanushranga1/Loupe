"""A compact map of the repository for the rewrite step: one line per source file, with its main names (decision 0019)."""

from __future__ import annotations

from itertools import groupby

from .server import LoupeServer, SymbolHit
from .types import TokenCounter

MAX_MAP_TOKENS = 2500
START_NAMES_PER_FILE = 6
ALL_PYTHON_FILES = "*.py"  # the server matches globs with fnmatch, where * also crosses folders


def _is_test_file(path: str) -> bool:
    parts = path.split("/")
    return "tests" in parts[:-1] or parts[-1].startswith("test_") or parts[-1] == "conftest.py"


def _public_top_level(hits: list[SymbolHit]) -> list[str]:
    return [
        hit.qualified_name for hit in hits if "." not in hit.qualified_name and not hit.qualified_name.startswith("_")
    ]


def _render(files: list[tuple[str, list[str]]], names_per_file: int) -> str:
    return "\n".join(f"{path}: {' '.join(names[:names_per_file])}" for path, names in files)


def build_repo_map(server: LoupeServer, count_tokens: TokenCounter, max_tokens: int = MAX_MAP_TOKENS) -> str:
    """Files sorted by path, at most K public top-level names each; K is lowered until the map fits."""
    hits = sorted(server.outline(ALL_PYTHON_FILES), key=lambda hit: (hit.file_path, hit.line_start))
    files = [
        (path, _public_top_level(list(group)))
        for path, group in groupby(hits, key=lambda hit: hit.file_path)
        if not _is_test_file(path)
    ]
    files = [(path, names) for path, names in files if names]
    for names_per_file in range(START_NAMES_PER_FILE, 0, -1):
        text = _render(files, names_per_file)
        if count_tokens(text) <= max_tokens:
            return text
    while files and count_tokens(_render(files, 1)) > max_tokens:
        files.pop()
    return _render(files, 1)

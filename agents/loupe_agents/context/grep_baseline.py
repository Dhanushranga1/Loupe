"""A stricter baseline than word counts: rank files by the task's words in paths and definition lines."""

from __future__ import annotations

import re
from pathlib import Path

from .baseline import DEFAULT_TOP_FILES, significant_words
from .types import ContextBundle, TokenCounter

DEFINITION = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+\w+", re.MULTILINE)


def _score(words: list[str], path: str, content: str) -> int:
    definitions = " ".join(match.group(0) for match in DEFINITION.finditer(content)).lower()
    return sum(path.lower().count(word) + definitions.count(word) for word in words)


def grep_defs_context(
    task: str, root: Path, count_tokens: TokenCounter, top_files: int = DEFAULT_TOP_FILES
) -> ContextBundle:
    words = significant_words(task)
    scored = []
    for path in sorted(root.rglob("*.py")):
        name = path.relative_to(root).as_posix()
        content = path.read_text(encoding="utf-8", errors="ignore")
        scored.append((_score(words, name, content), name, content))
    best = [item for item in sorted(scored, key=lambda item: (-item[0], item[1]))[:top_files] if item[0] > 0]
    text = "\n".join(f"## {name}\n{content}" for _, name, content in best)
    return ContextBundle(text, count_tokens(text), (), tuple(sorted(name for _, name, _ in best)))

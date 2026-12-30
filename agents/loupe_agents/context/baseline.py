"""The comparison point: what an agent does without Loupe, grep for the task's words and read whole files."""

from __future__ import annotations

import re
from pathlib import Path

from .types import ContextBundle, TokenCounter

# Same count the existing benchmark (core/loupe_core/eval/harness.py) uses.
DEFAULT_TOP_FILES = 5
MIN_WORD_LENGTH = 3


def significant_words(text: str) -> list[str]:
    return [word for word in re.findall(r"[a-zA-Z]+", text.lower()) if len(word) >= MIN_WORD_LENGTH]


def whole_file_context(
    task: str, root: Path, count_tokens: TokenCounter, top_files: int = DEFAULT_TOP_FILES
) -> ContextBundle:
    """The `top_files` Python files that mention the task's words most often, read in full."""
    words = significant_words(task)
    scored: list[tuple[int, str, str]] = []
    for path in sorted(root.rglob("*.py")):
        content = path.read_text(encoding="utf-8", errors="ignore")
        lowered = content.lower()
        scored.append((sum(lowered.count(word) for word in words), path.relative_to(root).as_posix(), content))
    best = sorted(scored, key=lambda item: (-item[0], item[1]))[:top_files]
    text = "\n".join(f"## {name}\n{content}" for score, name, content in best if score > 0)
    files = tuple(sorted(name for score, name, _ in best if score > 0))
    return ContextBundle(text, count_tokens(text), (), files)

"""Append-only usage log. Records counts only, never prompt or response text."""

from __future__ import annotations

import json
import time
from pathlib import Path

from loupe_agents.llm.messages import Usage


def append_usage(path: Path, role: str, model: str, usage: Usage) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": time.time(),
        "role": role,
        "model": model,
        "prompt_tokens": usage.prompt_tokens,
        "completion_tokens": usage.completion_tokens,
    }
    with path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")

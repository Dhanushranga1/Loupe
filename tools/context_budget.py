"""Size limits for the files agents load as context. Long context gets ignored."""

from __future__ import annotations

from pathlib import Path

ROOT_BUDGETS = {"CLAUDE.md": 100, "docs/ARCHITECTURE.md": 150, "docs/PROGRESS.md": 80}
NESTED_GUIDES = ["core/CLAUDE.md", "mcp_server/CLAUDE.md", "lens/CLAUDE.md", "agents/CLAUDE.md"]
NESTED_BUDGET = 40


def oversized_context(root: Path) -> dict[str, int]:
    budgets = ROOT_BUDGETS | dict.fromkeys(NESTED_GUIDES, NESTED_BUDGET)
    found: dict[str, int] = {}
    for name, limit in budgets.items():
        path = root / name
        if not path.is_file():
            continue
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > limit:
            found[f"context-over-budget {name} (limit {limit})"] = lines
    return found

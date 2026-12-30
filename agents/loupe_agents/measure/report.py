"""Writes the measurement as a readable table plus the raw rows."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

from .metrics import StrategySummary, TaskResult, Verdict


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def render_markdown(summaries: dict[str, StrategySummary], verdict: Verdict, token_cap: int) -> str:
    lines = [
        "# Context measurement",
        "",
        f"Loupe strategy token cap: {token_cap}. Baseline: top 5 files by word matches, read whole.",
        "",
        "| Strategy | Tasks | Mean tokens | Symbol recall | Scorable tasks | File recall |",
        "|---|---|---|---|---|---|",
    ]
    for name, row in summaries.items():
        lines.append(
            f"| {name} | {row.tasks} | {row.mean_tokens:.0f} | {_percent(row.mean_symbol_recall)} "
            f"| {row.recall_tasks} | {_percent(row.mean_file_recall)} |"
        )
    lines += ["", f"Gate: {'PASS' if verdict.passed else 'FAIL'}. {verdict.reason}", ""]
    return "\n".join(lines)


def write_report(
    out_dir: Path, results: list[TaskResult], summaries: dict[str, StrategySummary], verdict: Verdict, token_cap: int
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    (out_dir / f"{stamp}-agent-context.md").write_text(render_markdown(summaries, verdict, token_cap), encoding="utf-8")
    raw = {
        "token_cap": token_cap,
        "verdict": asdict(verdict),
        "summaries": {name: asdict(row) for name, row in summaries.items()},
        "tasks": [asdict(result) for result in results],
    }
    path = out_dir / f"{stamp}-agent-context.json"
    path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
    return path

"""Run the hand-written task set once: python -m loupe_agents.measure.practical --server-python <py> --workdir <dir>"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from loupe_agents.context.baseline import whole_file_context
from loupe_agents.context.builder import build_context, build_from_hits
from loupe_agents.context.expand import with_file_siblings
from loupe_agents.context.grep_baseline import grep_defs_context
from loupe_agents.context.server import LoupeServer
from loupe_agents.context.types import ContextBundle
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.groq import GroqClient
from loupe_agents.roles.rewrite_context import build_context_with_rewrite

from .__main__ import token_counter
from .practical_judge import PracticalTotals, PracticalVerdict, judge_rewrite, targets_found
from .practical_tasks import PRACTICAL_TASKS, PracticalTask
from .runner import export_commit, running_server

STRATEGIES = ("whole_files", "grep_defs", "loupe", "loupe_files", "loupe_rewrite")
SINGLE_CAP = 3000
EXPANDED_CAP = 20000
BUDGET = 20000


def contexts_for(
    task: PracticalTask, root: Path, server: LoupeServer, client: GroqClient
) -> dict[str, tuple[ContextBundle, int, list[str]]]:
    """strategy -> (context, model tokens, queries the model wrote)."""
    count = token_counter()
    hits = with_file_siblings(server.search(task.text, 10), server, 6)
    rewrite = build_context_with_rewrite(task.text, server, client, TokenLedger(BUDGET), EXPANDED_CAP, count)
    return {
        "whole_files": (whole_file_context(task.text, root, count), 0, []),
        "grep_defs": (grep_defs_context(task.text, root, count), 0, []),
        "loupe": (build_context(task.text, server, SINGLE_CAP, count), 0, []),
        "loupe_files": (build_from_hits(hits, server, EXPANDED_CAP, count), 0, []),
        "loupe_rewrite": (rewrite.bundle, rewrite.llm_tokens, list(rewrite.queries)),
    }


def run(
    root: Path, server: LoupeServer, client: GroqClient
) -> tuple[dict[str, PracticalTotals], list[dict[str, object]]]:
    tokens = {name: 0 for name in STRATEGIES}
    found = {name: 0 for name in STRATEGIES}
    rows: list[dict[str, object]] = []
    for task in PRACTICAL_TASKS:
        print("task:", task.text, flush=True)
        for name, (bundle, model_tokens, queries) in contexts_for(task, root, server, client).items():
            count = targets_found(task, bundle.text)
            tokens[name] += bundle.tokens + model_tokens
            found[name] += count
            rows.append(
                {
                    "task": task.text,
                    "strategy": name,
                    "tokens": bundle.tokens + model_tokens,
                    "found": count,
                    "queries": queries,
                }
            )
    totals = {name: PracticalTotals(tokens[name] // len(PRACTICAL_TASKS), found[name]) for name in STRATEGIES}
    return totals, rows


def render(totals: dict[str, PracticalTotals], verdict: PracticalVerdict) -> str:
    targets = sum(len(task.targets) for task in PRACTICAL_TASKS)
    lines = ["| Strategy | Mean tokens | Targets found |", "|---|---|---|"]
    lines += [f"| {name} | {row.tokens} | {row.found}/{targets} |" for name, row in totals.items()]
    lines.append("")
    lines.append("loupe_rewrite: " + ("PASS" if verdict.passed else "FAIL"))
    lines += [f"- {reason}" for reason in verdict.reasons]
    return "\n".join(lines)


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--commit", required=True, help="the commit the task set was written at (decision 0013)")
    parser.add_argument("--server-python", required=True)
    parser.add_argument("--workdir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=Path("benchmarks/results"))
    options = parser.parse_args(arguments)
    repo = options.repo.resolve()
    root = options.workdir / "tree"
    export_commit(repo, options.commit, root, repo)
    with running_server(options.server_python, root, options.workdir / "server.log") as server:
        totals, rows = run(root, server, GroqClient.from_env())
    verdict = judge_rewrite(
        totals["loupe_rewrite"], {name: totals[name] for name in ("whole_files", "grep_defs")}, totals["loupe_files"]
    )
    report = render(totals, verdict)
    print(report)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    options.out_dir.mkdir(parents=True, exist_ok=True)
    (options.out_dir / f"{stamp}-practical-tasks.md").write_text(report + "\n")
    (options.out_dir / f"{stamp}-practical-tasks.json").write_text(
        json.dumps(
            {"commit": options.commit, "totals": {k: asdict(v) for k, v in totals.items()}, "rows": rows}, indent=1
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Run a hand-written task set once: python -m loupe_agents.measure.practical --tasks 0018 --commit <sha> ..."""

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
from loupe_agents.context.repo_map import build_repo_map
from loupe_agents.context.server import LoupeServer
from loupe_agents.context.types import ContextBundle
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.groq import GroqClient
from loupe_agents.llm.metered import MeteredClient
from loupe_agents.roles.rewrite import interleave_hits, merge_hits, rewrite_queries
from loupe_agents.roles.rewrite_context import Merge, context_from_queries

from .__main__ import token_counter
from .practical_judge import PracticalTotals, PracticalVerdict, judge_gain, judge_rewrite, targets_found
from .practical_tasks import PRACTICAL_TASKS, PracticalTask
from .practical_tasks_map import MAP_TASKS
from .practical_tasks_merge import MERGE_TASKS
from .runner import export_commit, running_server

BASE_STRATEGIES = ("whole_files", "grep_defs", "loupe", "loupe_files", "loupe_rewrite")
TASK_SETS = {"0013": PRACTICAL_TASKS, "0018": MERGE_TASKS, "0019": MAP_TASKS}
SINGLE_CAP = 3000
EXPANDED_CAP = 20000
BUDGET = 20000
Context = tuple[ContextBundle, int, list[str]]  # context, model tokens, queries the model wrote


EXTRA_STRATEGY = {"0013": None, "0018": "loupe_interleave", "0019": "loupe_mapped"}


def _rewritten(
    task: str,
    server: LoupeServer,
    client: GroqClient,
    merge: Merge,
    repo_map: str | None = None,
    queries: list[str] | None = None,
) -> tuple[Context, int]:
    """A rewrite strategy's context; returns the model tokens the queries cost (0 when reusing `queries`)."""
    ledger = TokenLedger(BUDGET)
    written = queries or rewrite_queries(task, MeteredClient(client, ledger, "rewrite"), repo_map)
    bundle = context_from_queries(written, server, EXPANDED_CAP, token_counter(), merge)
    return (bundle, ledger.used, written), ledger.used


def contexts_for(
    task: PracticalTask, root: Path, server: LoupeServer, client: GroqClient, mode: str, repo_map: str
) -> dict[str, Context]:
    count = token_counter()
    hits = with_file_siblings(server.search(task.text, 10), server, 6)
    contexts: dict[str, Context] = {
        "whole_files": (whole_file_context(task.text, root, count), 0, []),
        "grep_defs": (grep_defs_context(task.text, root, count), 0, []),
        "loupe": (build_context(task.text, server, SINGLE_CAP, count), 0, []),
        "loupe_files": (build_from_hits(hits, server, EXPANDED_CAP, count), 0, []),
    }
    plain_merge = merge_hits if mode in ("0013", "0018") else interleave_hits
    contexts["loupe_rewrite"], _ = _rewritten(task.text, server, client, plain_merge)
    queries = contexts["loupe_rewrite"][2]
    if mode == "0018":  # same queries, other merge; charged the same one rewrite call
        bundle = context_from_queries(queries, server, EXPANDED_CAP, count, interleave_hits)
        contexts["loupe_interleave"] = (bundle, contexts["loupe_rewrite"][1], queries)
    if mode == "0019":
        contexts["loupe_mapped"], _ = _rewritten(task.text, server, client, interleave_hits, repo_map)
    return contexts


def run(
    root: Path, server: LoupeServer, client: GroqClient, tasks: tuple[PracticalTask, ...], mode: str
) -> tuple[dict[str, PracticalTotals], list[dict[str, object]], int]:
    """Totals per strategy, per-task rows, and the size in tokens of the repository map (0 unless mode 0019)."""
    repo_map = build_repo_map(server, token_counter()) if mode == "0019" else ""
    extra = EXTRA_STRATEGY[mode]
    names = (*BASE_STRATEGIES, *((extra,) if extra else ()))
    tokens = {name: 0 for name in names}
    found = {name: 0 for name in names}
    rows: list[dict[str, object]] = []
    for task in tasks:
        print("task:", task.text, flush=True)
        for name, (bundle, model_tokens, queries) in contexts_for(task, root, server, client, mode, repo_map).items():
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
    totals = {name: PracticalTotals(tokens[name] // len(tasks), found[name]) for name in names}
    return totals, rows, token_counter()(repo_map) if repo_map else 0


def verdict_for(totals: dict[str, PracticalTotals], mode: str) -> tuple[str, PracticalVerdict]:
    baselines = {name: totals[name] for name in ("whole_files", "grep_defs")}
    extra = EXTRA_STRATEGY[mode]
    if extra is None:
        return "loupe_rewrite", judge_rewrite(totals["loupe_rewrite"], baselines, totals["loupe_files"])
    return extra, judge_gain(totals[extra], baselines, totals["loupe_files"], totals["loupe_rewrite"])


def render(totals: dict[str, PracticalTotals], subject: str, verdict: PracticalVerdict, target_count: int) -> str:
    lines = ["| Strategy | Mean tokens | Targets found |", "|---|---|---|"]
    lines += [f"| {name} | {row.tokens} | {row.found}/{target_count} |" for name, row in totals.items()]
    lines += ["", f"{subject}: " + ("PASS" if verdict.passed else "FAIL")]
    lines += [f"- {reason}" for reason in verdict.reasons]
    return "\n".join(lines)


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--tasks", choices=sorted(TASK_SETS), required=True, help="which decision's task set")
    parser.add_argument("--commit", required=True, help="the commit the task set was written at")
    parser.add_argument("--server-python", required=True)
    parser.add_argument("--workdir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=Path("benchmarks/results"))
    options = parser.parse_args(arguments)
    tasks = TASK_SETS[options.tasks]
    repo = options.repo.resolve()
    root = options.workdir / "tree"
    export_commit(repo, options.commit, root, repo)
    with running_server(options.server_python, root, options.workdir / "server.log") as server:
        totals, rows, map_tokens = run(root, server, GroqClient.from_env(), tasks, options.tasks)
    subject, verdict = verdict_for(totals, options.tasks)
    report = render(totals, subject, verdict, sum(len(task.targets) for task in tasks))
    print(report)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    options.out_dir.mkdir(parents=True, exist_ok=True)
    (options.out_dir / f"{stamp}-practical-tasks-{options.tasks}.md").write_text(report + "\n")
    payload = {
        "commit": options.commit,
        "map_tokens": map_tokens,
        "totals": {k: asdict(v) for k, v in totals.items()},
        "rows": rows,
    }
    (options.out_dir / f"{stamp}-practical-tasks-{options.tasks}.json").write_text(json.dumps(payload, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Command line: python -m loupe_agents.measure --repo . --server-python <python with Loupe installed>"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from loupe_agents.context.types import TokenCounter
from loupe_agents.llm.estimate import estimate_tokens

from .history import tasks_from_history
from .metrics import TaskResult, judge, summarize
from .report import render_markdown, write_report
from .runner import RunSettings, measure_task


def token_counter() -> TokenCounter:
    """tiktoken-based counts when Loupe's core is installed (matching its own governor)."""
    try:
        from loupe_core.governor.budget import estimate_tokens as core_estimate
    except ImportError:
        return estimate_tokens
    return core_estimate


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare Loupe-built context with whole-file context.")
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--server-python", required=True, help="Python that can run `python -m loupe_cli.main`")
    parser.add_argument("--workdir", type=Path, required=True, help="Scratch folder for per-task checkouts")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--token-cap", type=int, default=3000)
    parser.add_argument("--out-dir", type=Path, default=Path("benchmarks/results"))
    return parser.parse_args(arguments)


def main(arguments: list[str]) -> int:
    options = parse_arguments(arguments)
    repo = options.repo.resolve()
    settings = RunSettings(options.server_python, options.token_cap, token_counter(), repo)
    options.workdir.mkdir(parents=True, exist_ok=True)
    results: list[TaskResult] = []
    for task in tasks_from_history(str(repo), options.limit):
        print(f"measuring {task.commit[:10]} {task.description[:60]}", flush=True)
        results += measure_task(task, repo, options.workdir, settings)
    summaries = summarize(results)
    verdict = judge(summaries["loupe"], summaries["whole_files"])
    print(render_markdown(summaries, verdict, options.token_cap))
    print("Saved", write_report(options.out_dir, results, summaries, verdict, options.token_cap))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

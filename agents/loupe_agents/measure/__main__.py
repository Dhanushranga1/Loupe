"""Command line: python -m loupe_agents.measure --repo . --server-python <python with Loupe installed>"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from loupe_agents.context.types import TokenCounter
from loupe_agents.llm.client import ChatClient, LLMError
from loupe_agents.llm.estimate import estimate_tokens
from loupe_agents.llm.groq import GroqClient

from .history import tasks_from_history
from .metrics import TaskResult, Verdict, judge, summarize
from .report import render_markdown, write_report
from .runner import MeasurementTask, RunSettings, measure_task, tasks_older_than


MINE_ALL = 1000  # more than any repository here has qualifying commits


def token_counter() -> TokenCounter:
    """tiktoken-based counts when Loupe's core is installed (matching its own governor)."""
    try:
        from loupe_core.governor.budget import estimate_tokens as core_estimate
    except ImportError:
        return estimate_tokens
    return core_estimate


def select_tasks(repo: str, limit: int, older_than: str | None) -> list[MeasurementTask]:
    if older_than is None:
        return tasks_from_history(repo, limit)
    try:
        return tasks_older_than(tasks_from_history(repo, MINE_ALL), older_than)[:limit]
    except ValueError as error:
        raise SystemExit(str(error)) from error


def lookup_client() -> ChatClient:
    try:
        return GroqClient.from_env()
    except LLMError as error:
        raise SystemExit(f"--lookup needs a model: {error}") from error


def parse_arguments(arguments: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare Loupe-built context with whole-file context.")
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--server-python", required=True, help="Python that can run `python -m loupe_cli.main`")
    parser.add_argument("--workdir", type=Path, required=True, help="Scratch folder for per-task checkouts")
    parser.add_argument("--limit", type=int, default=12, help="how many tasks to measure")
    parser.add_argument(
        "--older-than", help="only tasks from commits older than this one (to evaluate on unseen tasks)"
    )
    parser.add_argument("--token-cap", type=int, default=3000)
    parser.add_argument("--lookup", action="store_true", help="also measure the lookup agent (needs GROQ_API_KEY)")
    parser.add_argument("--lookup-budget", type=int, default=20000, help="model tokens allowed per task")
    parser.add_argument("--top-k", type=int, default=10, help="search results the single-shot strategy may use")
    parser.add_argument("--expand-files", type=int, default=0, help="also measure hits plus siblings from N files")
    parser.add_argument("--out-dir", type=Path, default=Path("benchmarks/results"))
    return parser.parse_args(arguments)


def main(arguments: list[str]) -> int:
    options = parse_arguments(arguments)
    repo = options.repo.resolve()
    client = lookup_client() if options.lookup else None
    settings = RunSettings(
        options.server_python,
        options.token_cap,
        token_counter(),
        repo,
        client,
        options.lookup_budget,
        options.top_k,
        options.expand_files,
    )
    options.workdir.mkdir(parents=True, exist_ok=True)
    results: list[TaskResult] = []
    for task in select_tasks(str(repo), options.limit, options.older_than):
        print(f"measuring {task.commit[:10]} {task.description[:60]}", flush=True)
        results += measure_task(task, repo, options.workdir, settings)
    summaries = summarize(results)
    verdicts: dict[str, Verdict] = {
        name: judge(row, summaries["whole_files"]) for name, row in summaries.items() if name != "whole_files"
    }
    print(render_markdown(summaries, verdicts, options.token_cap))
    print("Saved", write_report(options.out_dir, results, summaries, verdicts, options.token_cap))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

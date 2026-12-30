"""Colourful terminal output for a lookup run."""

from __future__ import annotations

import sys

from .summary import RunSummary
from .trace import Step

DIM, BOLD, RESET = "\033[2m", "\033[1m", "\033[0m"
CYAN, GREEN, YELLOW, RED = "\033[36m", "\033[32m", "\033[33m", "\033[31m"


def _paint(code: str, text: str) -> str:
    return f"{code}{text}{RESET}" if sys.stdout.isatty() else text


def _argument(call_arguments: dict[str, object]) -> str:
    return ", ".join(f"{key}={value!r}" for key, value in call_arguments.items())


def print_task(task: str, budget: int) -> None:
    print(_paint(BOLD, "Task"), task)
    print(_paint(DIM, f"model budget {budget} tokens"), "\n")


def print_step(step: Step) -> None:
    cost = f"{step.prompt_tokens} in / {step.completion_tokens} out, {step.tokens_so_far} so far, {step.seconds:.2f}s"
    print(_paint(CYAN, f"call {step.number}"), _paint(DIM, f"{step.model} {cost}"))
    if step.error:
        print(_paint(RED, "  error: " + step.error[:300]))
    if step.text.strip():
        print("  says:", step.text.strip()[:200])
    for call in step.calls:
        print("  calls", _paint(BOLD, call.name), _argument(call.arguments)[:200])


def print_results(step: Step) -> None:
    for call in step.calls:
        text = step.results.get(call.id)
        if text is None:
            continue
        for line in text.splitlines()[:8]:
            print(_paint(DIM, "    | " + line[:150]))
    print()


def print_summary(summary: RunSummary) -> None:
    verdict = _paint(GREEN, "finished") if summary.finished else _paint(RED, "ran out of steps, used fallback")
    print(_paint(BOLD, "Result"), verdict, f"in {len(summary.steps)} steps")
    if not summary.finished:
        print(_paint(RED, f"  why: {summary.stopped_because}"))
    print(
        f"  model tokens {summary.model_tokens}, context tokens {summary.context_tokens}, "
        f"total {summary.model_tokens + summary.context_tokens}"
    )
    print(_paint(BOLD, "Symbols handed to the coding agent"))
    for row in summary.selected:
        print(f"  {_paint(YELLOW, row.file + ':' + str(row.line))}  {row.signature[:100]}")
    if summary.unknown_ids:
        print(_paint(RED, f"  {len(summary.unknown_ids)} id(s) the model made up were dropped"))
    print()

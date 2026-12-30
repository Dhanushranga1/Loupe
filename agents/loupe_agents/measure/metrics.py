"""Per-task results, their summary, and the pass/fail rule for the Loupe context builder.

The rule is fixed here, before any real numbers exist, so it cannot be bent to fit them:
a Loupe strategy passes only if its mean tokens (context plus the strategy's own model calls) are at most 70% of the baseline's AND
its mean symbol recall is at least 80% of the baseline's.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

MAX_TOKEN_RATIO = 0.7
MIN_RECALL_RATIO = 0.8


@dataclass(frozen=True)
class TaskResult:
    commit: str
    description: str
    strategy: str
    tokens: int
    symbol_recall: float | None  # None when no ground-truth symbol exists in the indexed snapshot
    file_recall: float | None
    llm_tokens: int = 0  # the strategy's own model calls; already included in `tokens`


@dataclass(frozen=True)
class StrategySummary:
    tasks: int
    mean_tokens: float
    mean_symbol_recall: float | None
    recall_tasks: int
    mean_file_recall: float | None
    mean_llm_tokens: float = 0.0


@dataclass(frozen=True)
class Verdict:
    passed: bool
    reason: str


def recall(covered: set[str], truth: set[str]) -> float | None:
    if not truth:
        return None
    return len(covered & truth) / len(truth)


def _mean_or_none(values: list[float]) -> float | None:
    return mean(values) if values else None


def summarize(results: list[TaskResult]) -> dict[str, StrategySummary]:
    summaries: dict[str, StrategySummary] = {}
    for strategy in sorted({result.strategy for result in results}):
        rows = [result for result in results if result.strategy == strategy]
        symbol = [r.symbol_recall for r in rows if r.symbol_recall is not None]
        files = [r.file_recall for r in rows if r.file_recall is not None]
        summaries[strategy] = StrategySummary(
            len(rows),
            mean(r.tokens for r in rows),
            _mean_or_none(symbol),
            len(symbol),
            _mean_or_none(files),
            mean(r.llm_tokens for r in rows),
        )
    return summaries


def judge(loupe: StrategySummary, baseline: StrategySummary) -> Verdict:
    if loupe.mean_symbol_recall is None or baseline.mean_symbol_recall is None:
        return Verdict(False, "No task had a scorable ground-truth symbol, so recall cannot be compared.")
    token_ratio = loupe.mean_tokens / baseline.mean_tokens if baseline.mean_tokens else float("inf")
    recall_ratio = loupe.mean_symbol_recall / baseline.mean_symbol_recall if baseline.mean_symbol_recall else 0.0
    passed = token_ratio <= MAX_TOKEN_RATIO and recall_ratio >= MIN_RECALL_RATIO
    reason = f"tokens {token_ratio:.0%} of baseline (limit {MAX_TOKEN_RATIO:.0%}), recall {recall_ratio:.0%} of baseline (need {MIN_RECALL_RATIO:.0%})"
    return Verdict(passed, reason)

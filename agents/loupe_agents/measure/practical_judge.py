"""Scoring and the pass rule for the hand-written task set (decision 0013). Fixed before the run."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .practical_tasks import PracticalTask

MAX_TOKEN_RATIO = 0.7
MIN_FOUND_RATIO = 0.8
MIN_GAIN_OVER_FILES = 3


def targets_found(task: PracticalTask, text: str) -> int:
    return sum(1 for name in task.targets if re.search(rf"\b(?:def|class)\s+{re.escape(name)}\b", text))


@dataclass(frozen=True)
class PracticalTotals:
    tokens: int  # mean per task, including the strategy's own model calls
    found: int  # targets found over the whole set


@dataclass(frozen=True)
class PracticalVerdict:
    passed: bool
    reasons: tuple[str, ...]  # one line per failed condition


def judge_rewrite(
    rewrite: PracticalTotals, baselines: dict[str, PracticalTotals], loupe_files: PracticalTotals
) -> PracticalVerdict:
    reasons = []
    for name, base in baselines.items():
        if rewrite.tokens > MAX_TOKEN_RATIO * base.tokens:
            reasons.append(f"tokens {rewrite.tokens} above {MAX_TOKEN_RATIO:.0%} of {name} ({base.tokens})")
        if rewrite.found < MIN_FOUND_RATIO * base.found:
            reasons.append(f"found {rewrite.found} below {MIN_FOUND_RATIO:.0%} of {name} ({base.found})")
    if rewrite.found - loupe_files.found < MIN_GAIN_OVER_FILES:
        reasons.append(
            f"found {rewrite.found} is under {MIN_GAIN_OVER_FILES} more than loupe_files ({loupe_files.found})"
        )
    return PracticalVerdict(not reasons, tuple(reasons))


MIN_GAIN_OVER_RRF = 2


def judge_interleave(
    interleave: PracticalTotals,
    baselines: dict[str, PracticalTotals],
    loupe_files: PracticalTotals,
    rrf_rewrite: PracticalTotals,
) -> PracticalVerdict:
    """The rule of decision 0018."""
    reasons = []
    if interleave.found - rrf_rewrite.found < MIN_GAIN_OVER_RRF:
        reasons.append(
            f"found {interleave.found} is under {MIN_GAIN_OVER_RRF} more than loupe_rewrite ({rrf_rewrite.found})"
        )
    if interleave.found < loupe_files.found:
        reasons.append(f"found {interleave.found} is below loupe_files ({loupe_files.found})")
    for name, base in baselines.items():
        if interleave.tokens > MAX_TOKEN_RATIO * base.tokens:
            reasons.append(f"tokens {interleave.tokens} above {MAX_TOKEN_RATIO:.0%} of {name} ({base.tokens})")
        if interleave.found < MIN_FOUND_RATIO * base.found:
            reasons.append(f"found {interleave.found} below {MIN_FOUND_RATIO:.0%} of {name} ({base.found})")
    return PracticalVerdict(not reasons, tuple(reasons))

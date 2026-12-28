"""A hard token budget for one agent run, with per-role totals."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from loupe_agents.llm.messages import Usage

from .usage_log import append_usage


class BudgetExceeded(Exception):
    """The run has no tokens left for the requested call."""


@dataclass
class RoleTotals:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0


class TokenLedger:
    def __init__(self, budget_tokens: int, log_path: Path | None = None) -> None:
        self.budget_tokens = budget_tokens
        self._log_path = log_path
        self._roles: dict[str, RoleTotals] = defaultdict(RoleTotals)

    @property
    def used(self) -> int:
        return sum(role.prompt_tokens + role.completion_tokens for role in self._roles.values())

    @property
    def remaining(self) -> int:
        return self.budget_tokens - self.used

    def by_role(self) -> dict[str, RoleTotals]:
        return dict(self._roles)

    def ensure_room(self, tokens: int) -> None:
        if tokens > self.remaining:
            raise BudgetExceeded(f"Need up to {tokens} tokens but only {self.remaining} of {self.budget_tokens} remain")

    def record(self, role: str, usage: Usage, model: str = "") -> None:
        totals = self._roles[role]
        totals.calls += 1
        totals.prompt_tokens += usage.prompt_tokens
        totals.completion_tokens += usage.completion_tokens
        if self._log_path is not None:
            append_usage(self._log_path, role, model, usage)

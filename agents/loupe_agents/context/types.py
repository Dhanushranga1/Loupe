"""What every context strategy returns, so strategies can be compared directly."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

TokenCounter = Callable[[str], int]


@dataclass(frozen=True)
class ContextBundle:
    text: str
    tokens: int
    full_symbol_ids: tuple[str, ...] = ()  # symbols whose complete source is in `text`
    files: tuple[str, ...] = ()  # files that `text` draws from

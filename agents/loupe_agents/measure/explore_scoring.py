"""Tasks, rubric and scoring of the exploration test (decision 0020). Fixed before any run; do not edit to fit results."""

from __future__ import annotations

import re
from pathlib import Path

TASKS = {
    "A": "Explain, step by step, how a search query becomes the ranked list of symbols that the search tool "
    "returns. Name the module and function for each step, in order. Answer in under 400 words.",
    "B": "Explain what happens, step by step, when a tool call asks for a symbol's source and the session's token "
    "budget is involved: how its cost is worked out, how it is charged, what gets dropped, and what the caller sees "
    "when the budget runs out. Name the module and function for each step. Answer in under 400 words.",
}
RUBRIC = {
    "A": {
        "entry point": ("search_symbols_impl",),
        "keyword search": ("lexicalindex", "lexical"),
        "embedding search": ("semanticindex", "semantic"),
        "fusion": ("fuse", "fusion", "reciprocal rank"),
        "centrality": ("pagerank",),
        "reranking": ("rerank",),
        "diversity": ("mmr_select", "mmr"),
    },
    "B": {
        "entry point": ("get_symbol_impl",),
        "cost estimate": ("symbol_extraction_cost", "estimate_tokens"),
        "charging": ("request_symbols", "knapsack"),
        "dropping": ("evictioncache", "eviction", "evict"),
        "refusal": ("deniedresponse", "session_budget_exhausted", "exceeds_hard_ceiling"),
        "big symbols": ("decompos", "outline"),
    },
}
ORDER_A = (("fuse", "fusion", "reciprocal rank"), ("rerank",), ("mmr",))  # fusion, then reranking, then MMR


def _first_mention(text: str, terms: tuple[str, ...]) -> int | None:
    found = [text.find(term) for term in terms if term in text]
    return min(found) if found else None


def _in_order(text: str) -> bool:
    spots = [_first_mention(text, terms) for terms in ORDER_A]
    positions = [spot for spot in spots if spot is not None]
    return len(positions) == len(ORDER_A) and positions == sorted(positions)


def score(task: str, answer: str) -> dict[str, bool]:
    lowered = answer.lower()
    items = {name: any(term in lowered for term in terms) for name, terms in RUBRIC[task].items()}
    if task == "A":
        items["order"] = _in_order(lowered)
    return items


def invented_names(answer: str, tree: Path) -> list[str]:
    """Identifiers the answer puts in backticks that appear nowhere in the tree's Python source."""
    source = "\n".join(path.read_text(errors="ignore") for path in tree.rglob("*.py"))
    named = re.findall(r"`([A-Za-z_][A-Za-z0-9_]{3,})(?:\(\))?`", answer)
    candidates = {name for name in named if "_" in name or name != name.lower()}
    return sorted(name for name in candidates if not re.search(rf"\b{re.escape(name)}\b", source))

"""The hand-written task set of decision 0013. Fixed before any strategy ran on it; do not edit to fit results."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PracticalTask:
    text: str
    targets: tuple[str, ...]  # a target is found only if `def <name>` or `class <name>` is in the context


PRACTICAL_TASKS = (
    PracticalTask("Stop the diversity step from throwing away near-duplicate results so aggressively", ("mmr_select",)),
    PracticalTask("Re-order the final results with a different scoring model after the first ranking", ("rerank",)),
    PracticalTask("Make the estimate of how many tokens a piece of text costs more cautious", ("estimate_tokens",)),
    PracticalTask("Choose which symbols fit in the budget when the quick greedy choice is poor", ("knapsack_greedy",)),
    PracticalTask(
        "Handle a question that names a function differently from a vague question",
        ("detect_symbol_reference", "classify_intent"),
    ),
    PracticalTask("Treat recently changed code as more important in the ranking", ("compute_churn_scores",)),
    PracticalTask("Report unused functions in the repo", ("find_dead_code",)),
    PracticalTask("Skip files the user asked not to be indexed", ("load_loupeignore_patterns",)),
    PracticalTask("Record how long each tool call took", ("log_tool_call",)),
    PracticalTask("Decide whether to use the GPU for the embedding model", ("detect_gpu",)),
    PracticalTask("Find copy-pasted code", ("find_duplicates",)),
    PracticalTask("Read the repository settings, falling back to the user-wide ones", ("load_config",)),
)

"""The end state of one demo run, in a form both views can draw."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from loupe_agents.roles.lookup_context import LookupContext

from .trace import Located, Step, TracingClient, chosen_ids


@dataclass(frozen=True)
class RunSummary:
    task: str
    steps: tuple[Step, ...]
    finished: bool
    model_tokens: int
    context_tokens: int
    budget: int
    selected: tuple[Located, ...]  # what ended up in the context, in order
    unknown_ids: tuple[str, ...]  # ids the model named that no tool returned
    context_text: str
    stopped_because: str
    model: str = ""
    seconds: float = 0.0


def summarize_run(task: str, tracer: TracingClient, context: LookupContext, budget: int) -> RunSummary:
    seen = tracer.located()
    in_context = context.bundle.full_symbol_ids
    selected = tuple(seen[i] for i in in_context if i in seen)
    unknown = tuple(i for i in chosen_ids(tracer.steps) if i not in seen)
    return RunSummary(
        task,
        tuple(tracer.steps),
        context.finished,
        context.llm_tokens,
        context.bundle.tokens,
        budget,
        selected,
        unknown,
        context.bundle.text,
        context.stopped_because,
        next((step.model for step in tracer.steps if step.model), ""),
        sum(step.seconds for step in tracer.steps),
    )


def to_json(summary: RunSummary) -> str:
    """The whole trace as JSON, for audit or diffing two runs. Holds no keys: they never reach the messages."""
    return json.dumps(asdict(summary), indent=2, default=str)

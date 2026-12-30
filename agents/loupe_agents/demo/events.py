"""The events a run emits. The live page and the saved replay file both draw from this one stream."""

from __future__ import annotations

import threading
import time
from dataclasses import asdict
from typing import Any

from .summary import RunSummary
from .trace import Step


def _step_fields(step: Step) -> dict[str, Any]:
    return {
        "n": step.number,
        "model": step.model,
        "seconds": step.seconds,
        "tools": list(step.tools_offered),
        "new_messages": [asdict(m) for m in step.new_messages],
        "earlier": step.earlier_messages,
        "text": step.text,
        "calls": [{"id": c.id, "name": c.name, "arguments": c.arguments} for c in step.calls],
        "prompt_tokens": step.prompt_tokens,
        "completion_tokens": step.completion_tokens,
        "tokens_so_far": step.tokens_so_far,
        "error": step.error,
    }


class EventLog:
    """Append-only and thread-safe, so a browser opened late (or reloaded) can replay from the start."""

    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._changed = threading.Condition()
        self._began = time.monotonic()

    def add(self, kind: str, **fields: Any) -> None:
        event = {"type": kind, "t": round(time.monotonic() - self._began, 3), **fields}
        with self._changed:
            self._events.append(event)
            self._changed.notify_all()

    def since(self, index: int, wait_seconds: float) -> list[dict[str, Any]]:
        """Events from `index` on; waits up to `wait_seconds` for one to arrive."""
        with self._changed:
            if index >= len(self._events):
                self._changed.wait(wait_seconds)
            return self._events[index:]

    def all(self) -> list[dict[str, Any]]:
        with self._changed:
            return list(self._events)

    def started(self, task: str, budget: int, max_steps: int) -> None:
        self.add("start", task=task, budget=budget, max_steps=max_steps)

    def call_started(self, step: Step) -> None:
        self.add("call_start", **_step_fields(step))

    def call_finished(self, step: Step) -> None:
        self.add("call_end", **_step_fields(step))

    def results(self, step: Step) -> None:
        self.add("results", n=step.number, results=dict(step.results))

    def finished(self, summary: RunSummary) -> None:
        self.add(
            "done",
            finished=summary.finished,
            stopped_because=summary.stopped_because,
            model_tokens=summary.model_tokens,
            context_tokens=summary.context_tokens,
            seconds=summary.seconds,
            selected=[asdict(row) for row in summary.selected],
            unknown_ids=list(summary.unknown_ids),
            context_text=summary.context_text,
        )

    def retrying(self, attempt: int, status: str, wait_seconds: float) -> None:
        self.add("retry", attempt=attempt, status=status, wait=wait_seconds)

    def failed(self, message: str) -> None:
        self.add("crash", message=message)

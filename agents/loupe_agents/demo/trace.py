"""Records what the lookup agent did, as it happens, without changing how it behaves."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from loupe_agents.llm.client import ChatClient
from loupe_agents.llm.messages import ChatResponse, Message, ToolCall, ToolSpec

HIT_LINE = re.compile(r"^(?P<id>[0-9a-f]{8,}) (?P<file>\S+?):(?P<line>\d+) (?P<signature>.*)$")


@dataclass(frozen=True)
class Sent:
    """One message the model was shown."""

    role: str
    content: str


@dataclass
class Step:
    number: int
    model: str = ""
    seconds: float = 0.0
    new_messages: tuple[Sent, ...] = ()  # shown to the model for the first time in this call
    earlier_messages: int = 0  # how many were repeated from previous calls
    tools_offered: tuple[str, ...] = ()
    text: str = ""
    calls: tuple[ToolCall, ...] = ()
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tokens_so_far: int = 0
    error: str = ""
    results: dict[str, str] = field(default_factory=dict)  # tool call id -> what the tool returned


@dataclass(frozen=True)
class Located:
    id: str
    file: str
    line: int
    signature: str
    step: int = 0  # the model call whose tool result first showed this symbol
    via: str = ""  # the tool call that showed it


def _sent(message: Message) -> Sent:
    calls = "".join(f"\n-> {call.name}({call.arguments})" for call in message.tool_calls)
    return Sent(message.role, message.content + calls)


class TracingClient:
    """Wraps a chat client and records every call. Tool results arrive through `tool_result`."""

    def __init__(
        self,
        client: ChatClient,
        on_step: Callable[[Step], None] = lambda step: None,
        on_results: Callable[[Step], None] = lambda step: None,
        on_start: Callable[[Step], None] = lambda step: None,
    ) -> None:
        self._on_start = on_start
        self._client = client
        self._on_step = on_step
        self._on_results = on_results
        self._shown = 0
        self.steps: list[Step] = []

    def chat(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] | None = None, *, max_tokens: int = 1024
    ) -> ChatResponse:
        step = Step(
            len(self.steps) + 1,
            new_messages=tuple(_sent(m) for m in messages[self._shown :]),
            earlier_messages=min(self._shown, len(messages)),
            tools_offered=tuple(spec.name for spec in tools or ()),
            tokens_so_far=self.steps[-1].tokens_so_far if self.steps else 0,
        )
        before, self._shown = self._shown, len(messages) + 1  # the reply the agent appends next is already known to us
        self.steps.append(step)
        self._on_start(step)
        started = time.perf_counter()
        try:
            response = self._client.chat(messages, tools, max_tokens=max_tokens)
        except Exception as error:
            step.seconds = time.perf_counter() - started
            step.error = f"{type(error).__name__}: {error}"
            self._shown = before
            self._on_step(step)
            raise
        self._fill(step, response, time.perf_counter() - started)
        self._on_step(step)
        return response

    @staticmethod
    def _fill(step: Step, response: ChatResponse, seconds: float) -> None:
        reply = response.message
        step.seconds, step.model = seconds, response.model
        step.text, step.calls = reply.content, reply.tool_calls
        step.prompt_tokens, step.completion_tokens = response.usage.prompt_tokens, response.usage.completion_tokens
        step.tokens_so_far += response.usage.total_tokens

    def tool_result(self, call: ToolCall, text: str) -> None:
        """Called by the agent the moment a tool finishes, so the result shows up live."""
        for step in reversed(self.steps):
            if any(c.id == call.id for c in step.calls):
                step.results[call.id] = text
                self._on_results(step)
                return

    def located(self) -> dict[str, Located]:
        """Every symbol a tool ever showed the agent, by id, with where it first appeared."""
        found: dict[str, Located] = {}
        for step in self.steps:
            for call in step.calls:
                for line in step.results.get(call.id, "").splitlines():
                    match = HIT_LINE.match(line)
                    if match and match["id"] not in found:
                        via = f"{call.name}({', '.join(str(v) for v in call.arguments.values())})"
                        found[match["id"]] = Located(
                            match["id"], match["file"], int(match["line"]), match["signature"], step.number, via
                        )
        return found


def chosen_ids(steps: Sequence[Step]) -> list[str]:
    """The ids the agent passed to its last `finish` call, if it made one."""
    for step in reversed(steps):
        for call in step.calls:
            ids = call.arguments.get("symbol_ids") if call.name == "finish" else None
            if isinstance(ids, list):
                return [str(item) for item in ids]
    return []

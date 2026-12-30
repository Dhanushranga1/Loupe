"""The lookup agent: turns one task into several specific searches and picks what to read."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from loupe_agents.context.server import LoupeServer, SymbolHit
from loupe_agents.ledger.token_ledger import BudgetExceeded
from loupe_agents.llm.client import ChatClient, LLMError, ToolCallRejected
from loupe_agents.llm.messages import Message, ToolCall, ToolSpec
from loupe_agents.tools.lookup_tools import LOOKUP_TOOLS, LookupTools

# Short and fixed, so a provider that caches prompt prefixes can reuse it on every task.
SYSTEM_PROMPT = (
    "You choose which code to read for a task in a Python codebase. Search with specific "
    "identifiers or short phrases, trying several angles. Use list_file to see what else a "
    "promising file holds, and read_symbol to check one symbol's source. Then call finish once with "
    "the ids of the symbols that must be read or changed: at most 12, most important first. Use only ids that tools returned."
)
MAX_STEPS = 6
MAX_SELECTED = 12
MAX_REPLY_TOKENS = 800
MAX_SELECT_TOKENS = 2500  # reasoning models spend output tokens thinking; 800 left some with an empty answer
REMINDER = "Call finish with the symbol ids to read."
SELECT_PROMPT = (
    "You pick which symbols of a Python codebase must be read or changed for a task. Reply with only a JSON "
    'array of symbol ids, most important first, at most 12, for example ["id1", "id2"]. Use only ids from the list.'
)


@dataclass(frozen=True)
class LookupResult:
    hits: tuple[SymbolHit, ...]  # the chosen symbols, most important first
    finished: bool  # False when the agent ran out of steps or budget and we fell back
    steps: int
    unknown_ids: tuple[str, ...]  # ids the model named that no tool ever returned
    stopped_because: str = "finish called"  # why the loop ended


def _selection_messages(task: str, tools: LookupTools) -> list[Message]:
    candidates = f"Task: {task}\n\nCandidates ([read] means its source was inspected):\n{tools.digest()}"
    return [Message("system", SELECT_PROMPT), Message("user", candidates)]


def _rejection_note(error: ToolCallRejected, available: tuple[ToolSpec, ...]) -> str:
    names = ", ".join(spec.name for spec in available)
    problem = f"There is no tool {error.tool_name!r}." if error.tool_name else "That tool call was not valid."
    return f"{problem} Use only these tools, with valid JSON arguments: {names}."


def _ids_from_text(text: str) -> list[str] | None:
    """The first JSON array of strings in a plain-text reply, or None."""
    match = re.search(r"\[[^\[\]]*\]", text)
    try:
        found = json.loads(match.group(0)) if match else None
    except ValueError:
        return None
    return [str(item) for item in found] if isinstance(found, list) and all(isinstance(i, str) for i in found) else None


def _chosen_ids(call: ToolCall) -> list[str] | None:
    ids = call.arguments.get("symbol_ids")
    if isinstance(ids, list) and all(isinstance(item, str) for item in ids):
        return [str(item) for item in ids]
    return None


class LookupAgent:
    def __init__(
        self,
        client: ChatClient,
        server: LoupeServer,
        max_steps: int = MAX_STEPS,
        on_tool_result: Callable[[ToolCall, str], None] | None = None,
    ) -> None:
        self._on_tool_result = on_tool_result
        self._client = client
        self._server = server
        self._max_steps = max_steps

    def run(self, task: str) -> LookupResult:
        tools = LookupTools(self._server)
        messages = [Message("system", SYSTEM_PROMPT), Message("user", task)]
        for step in range(1, self._max_steps + 1):
            try:
                reply = self._ask(messages, step, task, tools)
            except (BudgetExceeded, LLMError) as error:
                return self._fallback(tools, step - 1, f"{type(error).__name__}: {error}")
            messages.append(reply)
            finished = self._finish(reply, tools, step)
            if finished is not None:
                return finished
            messages += self._answers(reply.tool_calls, tools)
        return self._fallback(tools, self._max_steps, f"no finish call within {self._max_steps} steps")

    def _ask(self, messages: list[Message], step: int, task: str, tools: LookupTools) -> Message:
        last = step == self._max_steps
        # The last step is a fresh prompt with no tools and no tool history. Continuing the old conversation
        # fails: models imitate its tool calls even when none are offered, and the API rejects the call.
        available: tuple[ToolSpec, ...] | None = None if last else LOOKUP_TOOLS
        sent = _selection_messages(task, tools) if last else messages
        room = MAX_SELECT_TOKENS if last else MAX_REPLY_TOKENS
        try:
            return self._client.chat(sent, available, max_tokens=room).message
        except ToolCallRejected as error:
            # Say what was wrong and ask once more; the note stays in the conversation.
            note = Message("user", _rejection_note(error, LOOKUP_TOOLS))
            messages.append(note)
            sent = [*sent, note] if last else messages
        except LLMError:
            pass  # one plain retry below
        return self._client.chat(sent, available, max_tokens=room).message

    def _answers(self, calls: tuple[ToolCall, ...], tools: LookupTools) -> list[Message]:
        if not calls:
            return [Message("user", REMINDER)]
        answers = []
        for call in calls:
            text = tools.run(call)
            if self._on_tool_result is not None:
                self._on_tool_result(call, text)
            answers.append(Message("tool", text, tool_call_id=call.id))
        return answers

    def _finish(self, reply: Message, tools: LookupTools, step: int) -> LookupResult | None:
        ids = next(
            (found for call in reply.tool_calls if call.name == "finish" and (found := _chosen_ids(call)) is not None),
            None,
        )
        if ids is None and step == self._max_steps and not reply.tool_calls:
            ids = _ids_from_text(reply.content)
        if ids is None:
            return None
        known = [tools.seen[i] for i in dict.fromkeys(ids) if i in tools.seen]
        unknown = tuple(i for i in dict.fromkeys(ids) if i not in tools.seen)
        return LookupResult(tuple(known[:MAX_SELECTED]), True, step, unknown)

    @staticmethod
    def _fallback(tools: LookupTools, steps: int, reason: str) -> LookupResult:
        """Never guess: take only what the tools actually showed, in the order shown."""
        return LookupResult(tuple(list(tools.seen.values())[:MAX_SELECTED]), False, steps, (), reason)

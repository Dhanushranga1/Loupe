"""A scripted client for tests and offline runs. It never touches the network."""

from __future__ import annotations

from collections.abc import Sequence

from .client import LLMError
from .messages import ChatResponse, Message, ToolSpec, Usage


def text_response(text: str, prompt_tokens: int = 10, completion_tokens: int = 5) -> ChatResponse:
    return ChatResponse(Message("assistant", text), Usage(prompt_tokens, completion_tokens), "fake")


class FakeClient:
    def __init__(self, responses: Sequence[ChatResponse]) -> None:
        self._responses = list(responses)
        self.calls: list[list[Message]] = []
        self.tools_offered: list[list[str]] = []

    def chat(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] | None = None, *, max_tokens: int = 1024
    ) -> ChatResponse:
        self.calls.append(list(messages))
        self.tools_offered.append([spec.name for spec in tools or ()])
        if not self._responses:
            raise LLMError("FakeClient ran out of scripted responses")
        return self._responses.pop(0)

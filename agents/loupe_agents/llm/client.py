"""The one interface every model backend implements."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from .messages import ChatResponse, Message, ToolSpec


class LLMError(Exception):
    """A model call failed in a way the caller cannot fix by retrying."""


class ToolCallRejected(LLMError):
    """The model produced a tool call the API refused (unknown tool, or arguments that are not valid JSON).

    The caller can tell the model what went wrong and ask again."""

    def __init__(self, message: str, tool_name: str | None = None) -> None:
        super().__init__(message)
        self.tool_name = tool_name


class ChatClient(Protocol):
    def chat(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] | None = None, *, max_tokens: int = 1024
    ) -> ChatResponse: ...

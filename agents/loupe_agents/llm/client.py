"""The one interface every model backend implements."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from .messages import ChatResponse, Message, ToolSpec


class LLMError(Exception):
    """A model call failed in a way the caller cannot fix by retrying."""


class ChatClient(Protocol):
    def chat(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] | None = None, *, max_tokens: int = 1024
    ) -> ChatResponse: ...

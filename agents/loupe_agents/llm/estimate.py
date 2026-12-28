"""Rough token counts for budget checks made before a call. Real usage comes from the provider."""

from __future__ import annotations

from collections.abc import Sequence

from .messages import Message, ToolSpec

CHARS_PER_TOKEN = 4


def estimate_tokens(text: str) -> int:
    return -(-len(text) // CHARS_PER_TOKEN)


def estimate_prompt_tokens(messages: Sequence[Message], tools: Sequence[ToolSpec] | None) -> int:
    total = sum(estimate_tokens(message.content) + 4 for message in messages)
    total += sum(estimate_tokens(f"{tool.name}{tool.description}{tool.parameters}") for tool in tools or [])
    return total

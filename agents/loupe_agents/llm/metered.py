"""Wraps any chat client so every call is checked against, and charged to, a ledger."""

from __future__ import annotations

from collections.abc import Sequence

from loupe_agents.ledger.token_ledger import TokenLedger

from .client import ChatClient
from .estimate import estimate_prompt_tokens
from .messages import ChatResponse, Message, ToolSpec


class MeteredClient:
    def __init__(self, client: ChatClient, ledger: TokenLedger, role: str) -> None:
        self._client = client
        self._ledger = ledger
        self._role = role

    def chat(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] | None = None, *, max_tokens: int = 1024
    ) -> ChatResponse:
        # Worst case: the whole prompt plus a completion that uses every allowed token.
        self._ledger.ensure_room(estimate_prompt_tokens(messages, tools) + max_tokens)
        response = self._client.chat(messages, tools, max_tokens=max_tokens)
        self._ledger.record(self._role, response.usage, response.model)
        return response
